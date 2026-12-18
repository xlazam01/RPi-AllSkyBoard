"""Main service: sensor thread, 1 s policy loop, heartbeat, MQTT telemetry.

    allsky-controller [--config PATH] [--dry-run] [--once] [-v]

--dry-run  no GPIO/PWM (FakeBoard): sensors and MQTT only. For use before the board exists.
--once     read every sensor once, print JSON, exit. No GPIO, no MQTT.
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import signal
import threading
import time
from collections import deque
from datetime import datetime, timezone

from . import __version__, config as config_mod
from .heartbeat import Heartbeat
from .physics import dew_point, sqm_from_lux, sun_altitude
from .policy import Inputs, State, decide

log = logging.getLogger("allsky_controller")

SENSOR_KEYS = ("dome_temp", "dome_rh", "dome_dew", "air_temp", "air_rh", "air_dew", "sky_lux",
               "ir_sky", "ir_ambient", "lightning_count", "lightning_km")
# Device -> the values it provides (they turn NaN after `sensor_fail_limit` failed reads).
DEVICE_KEYS = {
    "dome": ("dome_temp", "dome_rh", "dome_dew"),
    "air": ("air_temp", "air_rh", "air_dew"),
    "light": ("sky_lux",),
    "ir": ("ir_sky", "ir_ambient"),
    "lightning": ("lightning_count", "lightning_km"),
}
LIGHTNING_WINDOW_S = 900.0  # lightning_count / lightning_km cover the strikes of the last 15 min


class Sensors:
    """Reads all sensors every period in its own thread. A value turns NaN after `fail_limit` failed reads."""

    def __init__(self, cfg: dict, clock=time.monotonic):
        self.cfg, self.clock = cfg, clock
        self._values = {k: math.nan for k in SENSOR_KEYS}
        self._fails = {name: 0 for name in DEVICE_KEYS}
        self._strikes: deque[tuple[float, float | None]] = deque()  # (time, km or None = out of range)
        self._dev: dict[str, object] = {}
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def _open(self, name: str):
        from .sensors import As3935, Mlx90614, Sht30, Tsl2591
        i = self.cfg["i2c"]
        if name not in self._dev:
            if name == "dome":
                self._dev[name] = Sht30(i["dome_bus"], i["dome_sht30"])
            elif name == "air":
                self._dev[name] = Sht30(i["air_bus"], i["air_sht30"])
            elif name == "light":
                self._dev[name] = Tsl2591(i["light_bus"], i["tsl2591"])
            elif name == "ir":
                self._dev[name] = Mlx90614(i["ir_bus"], i["mlx90614"])
            else:
                self._dev[name] = As3935(i["lightning_bus"], i["as3935"], i["as3935_afe"], i["as3935_tun_cap"])
        return self._dev[name]

    def _drop(self, name: str) -> None:
        dev = self._dev.pop(name, None)
        if dev is not None:
            try:
                dev.close()
            except OSError:
                pass

    def _lightning(self, ev) -> dict[str, float]:
        now = self.clock()
        if ev.kind == "lightning":
            self._strikes.append((now, ev.distance_km))
            log.info("lightning: %s, energy %d", "out of range" if ev.distance_km is None else
                     f"{ev.distance_km:.0f} km", ev.energy)
        elif ev.kind:
            log.debug("AS3935: %s", ev.kind)
        while self._strikes and self._strikes[0][0] < now - LIGHTNING_WINDOW_S:
            self._strikes.popleft()
        last_km = self._strikes[-1][1] if self._strikes else None
        return {"lightning_count": float(len(self._strikes)),
                "lightning_km": math.nan if last_km is None else last_km}

    def read_all(self) -> dict[str, float]:
        new: dict[str, float] = {}
        for name in DEVICE_KEYS:
            try:
                dev = self._open(name)
                if name == "light":
                    new["sky_lux"] = dev.read().lux
                elif name == "ir":
                    new["ir_sky"], new["ir_ambient"] = dev.read()
                elif name == "lightning":
                    new.update(self._lightning(dev.read()))
                else:
                    t, rh = dev.read()
                    new.update({f"{name}_temp": t, f"{name}_rh": rh, f"{name}_dew": dew_point(t, rh)})
                if self._fails[name]:
                    log.info("sensor %s back after %d failures", name, self._fails[name])
                self._fails[name] = 0
            except (OSError, ValueError) as e:
                self._drop(name)  # reopen next time (bus may come back)
                self._fails[name] += 1
                if self._fails[name] in (1, self.cfg["loop"]["sensor_fail_limit"]) or self._fails[name] % 360 == 0:
                    log.warning("sensor %s read failed (%d): %s", name, self._fails[name], e)
        with self._lock:
            self._values.update(new)
            limit = self.cfg["loop"]["sensor_fail_limit"]
            for name, keys in DEVICE_KEYS.items():
                if self._fails[name] >= limit:
                    for k in keys:
                        self._values[k] = math.nan
            return dict(self._values)

    def snapshot(self) -> dict[str, float]:
        with self._lock:
            return dict(self._values)

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="sensors", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        period = self.cfg["loop"]["sensor_period_s"]
        while not self._stop.is_set():
            self.read_all()
            self._stop.wait(period)

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)
        for name in list(self._dev):
            self._drop(name)


class Controller:
    def __init__(self, cfg: dict, board, mqtt, sensors: Sensors, clock=time.monotonic, utcnow=None, dashboard=None):
        self.cfg, self.board, self.mqtt, self.sensors = cfg, board, mqtt, sensors
        self.dashboard = dashboard
        self.clock = clock
        self.utcnow = utcnow or (lambda: datetime.now(timezone.utc))
        self.hb = Heartbeat(board.set_heartbeat, cfg["loop"]["heartbeat_hz"], cfg["loop"]["alive_timeout_s"], clock)
        self.state = State()
        self._driven_cover: str | None = None
        self._cover_until: float | None = None
        self._next_pub = 0.0
        self.last = None

    def step(self) -> None:
        """One policy tick. Raises if an output can't be set: then tick() is skipped and the heartbeat stops."""
        now = self.clock()
        site = self.cfg["site"]
        v = self.sensors.snapshot()
        inp = Inputs(now=now, sun_alt_deg=sun_altitude(self.utcnow(), site["latitude"], site["longitude"]),
                     dome_temp_c=v["dome_temp"], dome_dew_c=v["dome_dew"], cpu_temp_c=self.board.cpu_temp(),
                     fan_rpm=self.board.fan_rpm(), overrides=self.mqtt.overrides() if self.mqtt else {},
                     air_temp_c=v["air_temp"], air_dew_c=v["air_dew"])
        out, self.state = decide(self.cfg, inp, self.state)
        self.board.set_heater(out.heater_duty)
        self.board.set_fan(out.fan_on)
        self._drive_cover(out.cover, now)
        self.hb.tick()
        self.last = (inp, out, v)
        if now >= self._next_pub:
            self._next_pub = now + self.cfg["loop"]["sensor_period_s"]
            state = self.state_dict(inp, out, v)
            if self.mqtt:
                self._publish(inp, out, v, state)
            if self.dashboard:
                try:
                    self.dashboard.update(state)
                except OSError:  # a full disk or a permission problem must not stop the heartbeat
                    log.exception("dashboard write failed")

    def state_dict(self, inp: Inputs, out, v: dict) -> dict:
        nn = lambda x, nd=3: None if x is None or math.isnan(x) else round(x, nd)  # noqa: E731
        return {
            "version": __version__,
            "time": self.utcnow().isoformat(timespec="seconds"),
            "sensors": {k: nn(x) for k, x in v.items()},
            "dew_margin": nn(v["dome_temp"] - v["dome_dew"], 2),
            "sky_sqm": nn(sqm_from_lux(v["sky_lux"]), 2),
            "ir_delta": nn(v["ir_sky"] - v["ir_ambient"], 2),
            "sun_alt_deg": nn(inp.sun_alt_deg, 2),
            "cpu_temp_c": nn(inp.cpu_temp_c, 1),
            "fan_rpm": nn(inp.fan_rpm, 0),
            "outputs": {"heater_duty": out.heater_duty, "fan_on": out.fan_on, "cover": out.cover},
            "sources": out.sources,
            "overrides": {k: {"value": o.value, "expires_in_s": round(o.expires - inp.now)}
                          for k, o in inp.overrides.items()},
            "alarms": list(out.alarms),
            "heartbeat": self.hb.running,
        }

    def _drive_cover(self, want: str | None, now: float) -> None:
        c = self.cfg["cover"]
        # Move only while the heartbeat runs (PERMIT high, servo has 5 V); stop pulses after drive_s.
        if want is not None and want != self._driven_cover and self.hb.running:
            self.board.set_servo_us(c["open_us"] if want == "open" else c["closed_us"])
            self._driven_cover, self._cover_until = want, now + c["drive_s"]
            log.info("cover -> %s", want)
        elif self._cover_until is not None and now >= self._cover_until:
            self.board.set_servo_us(None)
            self._cover_until = None

    def _publish(self, inp: Inputs, out, v: dict, state: dict) -> None:
        from .mqttlink import fmt
        m = self.mqtt
        for key, topic in (("dome_temp", "dome/temp"), ("dome_rh", "dome/rh"), ("dome_dew", "dome/dewpoint"),
                           ("air_temp", "air/temp"), ("air_rh", "air/rh"), ("air_dew", "air/dewpoint"),
                           ("sky_lux", "sky/lux"), ("ir_sky", "sky/ir_temp"), ("ir_ambient", "sky/ir_ambient"),
                           ("lightning_count", "lightning/count_15min"), ("lightning_km", "lightning/distance_km")):
            m.publish(f"sensor/{topic}", fmt(v[key]))
        m.publish("sensor/dome/dew_margin", fmt(v["dome_temp"] - v["dome_dew"]))
        m.publish("sensor/sky/sqm", fmt(sqm_from_lux(v["sky_lux"])))
        m.publish("sensor/sky/ir_delta", fmt(v["ir_sky"] - v["ir_ambient"]))
        m.publish("controller/fan/rpm", fmt(inp.fan_rpm))
        m.publish("controller/heater/duty", fmt(out.heater_duty))
        m.publish("controller/pi/cpu_temp", fmt(inp.cpu_temp_c))
        m.publish("controller/state", json.dumps(state), retain=True)

    def run(self, stop: threading.Event) -> None:
        self.sensors.start()
        self.hb.start()
        period = self.cfg["loop"]["policy_period_s"]
        try:
            while not stop.is_set():
                try:
                    self.step()
                except Exception:  # noqa: BLE001 - no tick on failure: the heartbeat stops by itself
                    log.exception("policy step failed")
                stop.wait(period)
        finally:
            self.shutdown()

    def shutdown(self) -> None:
        log.info("shutting down: outputs off, heartbeat stopped")
        for f in (lambda: self.board.set_heater(0), lambda: self.board.set_fan(False),
                  lambda: self.board.set_servo_us(None)):
            try:
                f()
            except Exception:  # noqa: BLE001
                log.exception("output off failed")
        self.hb.stop()
        self.sensors.stop()
        self.board.close()
        if self.mqtt:
            self.mqtt.close()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="allsky-controller")
    ap.add_argument("--config", default="/etc/allsky-controller/config.toml")
    ap.add_argument("--dry-run", action="store_true", help="no GPIO/PWM; sensors and MQTT only")
    ap.add_argument("--once", action="store_true", help="read sensors once, print JSON, exit")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if a.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    cfg = config_mod.load(a.config)

    if a.once:
        s = Sensors(cfg)
        vals = s.read_all()
        s.stop()
        print(json.dumps({k: (None if math.isnan(x) else round(x, 3)) for k, x in vals.items()}, indent=2))
        return 0

    from .hw import Board, FakeBoard
    from .mqttlink import MqttLink
    board = FakeBoard(cfg) if a.dry_run else Board(cfg)
    dash = None
    if cfg["dashboard"]["enabled"]:
        from .dashboard import Dashboard
        try:
            dash = Dashboard(cfg)
        except OSError:
            log.exception("dashboard disabled: cannot use %s", cfg["dashboard"]["dir"])
    ctl = Controller(cfg, board, MqttLink(cfg), Sensors(cfg), dashboard=dash)
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    log.info("allsky-controller %s started%s", __version__, " (dry run)" if a.dry_run else "")
    ctl.run(stop)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
