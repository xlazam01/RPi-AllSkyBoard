"""Output decisions: heater duty, fan, lens cover, alarms. Pure logic: values in, outputs out, no hardware.

Times are monotonic seconds supplied by the caller, so tests control the clock.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Override:
    value: object  # heater: duty 0..100, fan: bool, cover: "open" | "closed"
    expires: float  # monotonic seconds


@dataclass(frozen=True)
class Inputs:
    now: float  # monotonic seconds
    sun_alt_deg: float
    dome_temp_c: float  # NaN when invalid
    dome_dew_c: float  # NaN when invalid
    cpu_temp_c: float  # NaN when unknown
    fan_rpm: float  # NaN when not measured yet
    overrides: dict[str, Override] = field(default_factory=dict)
    air_temp_c: float = math.nan  # outside-air SHT30, NaN when invalid
    air_dew_c: float = math.nan


@dataclass
class State:
    fan_on: bool = False
    fan_on_since: float | None = None
    cover: str | None = None  # None until the first decision


@dataclass(frozen=True)
class Outputs:
    heater_duty: float
    fan_on: bool
    cover: str | None  # None = cover disabled
    alarms: tuple[str, ...]
    sources: dict  # which rule decided each output, for telemetry


def _active(ov: dict[str, Override], name: str, now: float) -> Override | None:
    o = ov.get(name)
    return o if o is not None and now < o.expires else None


def heater_duty(cfg: dict, inp: Inputs) -> tuple[float, str]:
    h = cfg["heater"]
    if not h["enabled"]:
        return 0.0, "disabled"
    o = _active(inp.overrides, "heater", inp.now)
    if o is not None:
        return min(max(float(o.value), 0.0), h["max_duty"]), "override"
    # The dome glass sits near outside-air temperature (colder under a clear sky), while the dome SHT30 reads the
    # warm air inside. The outside-air margin says how much fog risk there is; the heater can't change it, so on its
    # own it would run flat out all night (2026-12-16: 100 % for hours, dome air 22 K above outside). The dome air's
    # lift above the outside dew point is the feedback: the demand fades out as the lift reaches dome_lift_off_k,
    # and the duty settles where the Pi's heat plus the heater hold it. The dome's own dew margin is a second demand;
    # whichever asks for more heat wins.
    ramp = lambda x, off, full: min(max((off - x) / (off - full), 0.0), 1.0)
    off, full = h["margin_off_k"], h["margin_full_k"]
    air_ok = not (math.isnan(inp.air_temp_c) or math.isnan(inp.air_dew_c))
    dome_ok = not (math.isnan(inp.dome_temp_c) or math.isnan(inp.dome_dew_c))
    if not air_ok and not dome_ok:
        return min(max(h["fallback_duty"], 0.0), h["max_duty"]), "fallback"
    best = (0.0, "dew_air" if air_ok else "dew_dome")
    if air_ok:
        frac = ramp(inp.air_temp_c - inp.air_dew_c, off, full)
        if dome_ok:  # closed loop on the dome air; without the dome sensor the air demand runs open loop
            frac *= ramp(inp.dome_temp_c - inp.air_dew_c, h["dome_lift_off_k"], h["dome_lift_full_k"])
            best = (frac, "dome_lift")
        else:
            best = (frac, "dew_air")
    if dome_ok:
        frac = ramp(inp.dome_temp_c - inp.dome_dew_c, off, full)
        if frac > best[0]:
            best = (frac, "dew_dome")
    return round(best[0] * h["max_duty"], 1), best[1]


def fan_on(cfg: dict, inp: Inputs, prev_on: bool) -> tuple[bool, str]:
    f = cfg["fan"]
    o = _active(inp.overrides, "fan", inp.now)
    if o is not None:
        return bool(o.value), "override"
    cpu, margin = inp.cpu_temp_c, inp.dome_temp_c - inp.dome_dew_c
    if not math.isnan(cpu) and cpu >= f["cpu_on_c"]:
        return True, "cpu"
    if not math.isnan(margin) and margin < f["dew_margin_on_k"]:
        return True, "dew"
    # Hysteresis: stay on until both reasons are clearly gone.
    if prev_on:
        cpu_hold = not math.isnan(cpu) and cpu > f["cpu_off_c"]
        dew_hold = not math.isnan(margin) and margin < f["dew_margin_off_k"]
        if cpu_hold or dew_hold:
            return True, "hold"
    return False, "idle"


def cover(cfg: dict, inp: Inputs, prev: str | None) -> tuple[str | None, str]:
    c = cfg["cover"]
    if not c["enabled"]:
        return None, "disabled"
    o = _active(inp.overrides, "cover", inp.now)
    if o is not None:
        return str(o.value), "override"
    if math.isnan(inp.sun_alt_deg):
        return "closed", "no-sun"  # can't tell day from night: protect the lens
    thr, hyst = c["close_sun_alt_deg"], c["hysteresis_deg"]
    if prev == "open":
        return ("closed" if inp.sun_alt_deg > thr + hyst else "open"), "sun"
    if prev == "closed":
        return ("open" if inp.sun_alt_deg < thr - hyst else "closed"), "sun"
    return ("closed" if inp.sun_alt_deg > thr else "open"), "sun"


def decide(cfg: dict, inp: Inputs, st: State) -> tuple[Outputs, State]:
    duty, h_src = heater_duty(cfg, inp)
    fan, f_src = fan_on(cfg, inp, st.fan_on)
    cov, c_src = cover(cfg, inp, st.cover)

    since = st.fan_on_since if (fan and st.fan_on) else (inp.now if fan else None)
    alarms = []
    if math.isnan(inp.dome_temp_c):
        alarms.append("dome_sensor_invalid")
    if fan and since is not None and inp.now - since >= cfg["fan"]["spinup_s"]:
        if math.isnan(inp.fan_rpm) or inp.fan_rpm < cfg["fan"]["min_rpm"]:
            # The Pi has no direct view of PERMIT: a stalled fan means a dead fan or the watchdog cut 12 V.
            alarms.append("fan_no_rpm")
    out = Outputs(duty, fan, cov, tuple(alarms), {"heater": h_src, "fan": f_src, "cover": c_src})
    return out, State(fan_on=fan, fan_on_since=since, cover=cov if cov is not None else st.cover)
