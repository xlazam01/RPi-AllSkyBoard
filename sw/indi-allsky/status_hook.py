#!/usr/bin/python3
"""indi-allsky image pre-save hook: status words and trends for the image label.

indi-allsky runs this before every saved image (IMAGE_SAVE_HOOK_PRE) with a bare environment: no PATH or HOME, only
DATA_JSON (the file to write), EXPOSURE, NIGHT, SUNALT, ..., SENSOR_TEMP_n and SENSOR_USER_n (formatted '%.3f',
'nan' when invalid). It must finish within IMAGE_SAVE_HOOK_TIMEOUT (5 s) and exit 0; the JSON keys custom_1..9
become the label variables {custom_1}..{custom_9}.

Slots (see apply_sensor_config.py): 10 dome temp, 11 dome RH, 12 dome dew, 13 outside temp, 14 outside RH,
20 outside dew, 22 TSL SQM, 23 fan rpm, 24 dome dew margin, 30 IR sky, 31 IR body, 32 sky - body,
33 lightning strikes in 15 min, 34 last strike km.

custom_1: status words, most urgent first (SENSOR FAIL, LIGHTNING, DEW RISK, the sky from the IR difference, FOG?)
custom_2: lightning in words ("none in 15 min" instead of "nan km")
custom_3: 30-minute trends of the outside temperature, the IR sky difference and the dome dew margin

The cloud thresholds are first guesses for a GY-906 behind no window: calibrate them against the star count on
clear and overcast nights.
"""

import json
import math
import os
import sys
import time
from pathlib import Path

STATE_FILE = Path("/var/tmp/allsky-status-hook.json")

IR_CLEAR_MAX = -20.0   # sky - sensor body at or below this: CLEAR
IR_CLOUDY_MIN = -10.0  # at or above this: CLOUDY; in between: PARTLY CLOUDY
DEW_RISK_K = 3.0       # dome dew margin below this: DEW RISK
FOG_RH = 95.0          # outside RH at or above this with a dew spread below FOG_SPREAD_K: FOG?
FOG_SPREAD_K = 1.0
TREND_S = 30 * 60      # trend window
TREND_MIN_AGE_S = 25 * 60  # need a sample at least this old to show a trend
KEEP_S = 45 * 60       # history kept in the state file
TREND_SHOW_K = 0.5     # smaller changes show as →

SLOT = {"dome_temp": 10, "dome_rh": 11, "dome_dew": 12, "air_temp": 13, "air_rh": 14, "air_dew": 20,
        "sky_sqm": 22, "fan_rpm": 23, "dew_margin": 24, "ir_sky": 30, "ir_body": 31, "ir_delta": 32,
        "strikes": 33, "strike_km": 34}
# A sensor counts as failed when its main value is nan.
FAIL_CHECK = {"dome": "dome_temp", "outside": "air_temp", "IR": "ir_sky"}
TRENDS = (("outside", "air_temp"), ("sky IR", "ir_delta"), ("dew margin", "dew_margin"))


def read_values(env) -> dict:
    out = {}
    for name, slot in SLOT.items():
        try:
            out[name] = float(env.get(f"SENSOR_USER_{slot}", "nan"))
        except ValueError:
            out[name] = math.nan
    return out


def ok(x) -> bool:
    return x is not None and not math.isnan(x)


def sky_word(ir_delta: float) -> str:
    if not ok(ir_delta):
        return ""
    if ir_delta <= IR_CLEAR_MAX:
        return "CLEAR"
    if ir_delta >= IR_CLOUDY_MIN:
        return "CLOUDY"
    return "PARTLY CLOUDY"


def status_words(v: dict) -> str:
    words = []
    failed = [label for label, key in FAIL_CHECK.items() if not ok(v[key])]
    if failed:
        words.append("SENSOR FAIL: " + ", ".join(failed))
    if ok(v["strikes"]) and v["strikes"] > 0:
        words.append("LIGHTNING")
    if ok(v["dew_margin"]) and v["dew_margin"] < DEW_RISK_K:
        words.append("DEW RISK")
    sky = sky_word(v["ir_delta"])
    if sky:
        words.append(sky)
    if ok(v["air_rh"]) and ok(v["air_temp"]) and ok(v["air_dew"]) \
            and v["air_rh"] >= FOG_RH and v["air_temp"] - v["air_dew"] < FOG_SPREAD_K:
        words.append("FOG?")
    return "  ".join(words) if words else "OK"


def lightning_text(v: dict) -> str:
    n = v["strikes"]
    if not ok(n):
        return "sensor n/a"
    if n <= 0:
        return "none in 15 min"
    dist = f"last {v['strike_km']:.0f} km" if ok(v["strike_km"]) else "distance n/a"
    return f"{n:.0f} in 15 min, {dist}"


def update_history(history: list, now: float, v: dict) -> list:
    sample = {"t": now} | {key: v[key] for _, key in TRENDS}
    return [h for h in history if now - h.get("t", 0) <= KEEP_S] + [sample]


def trend_text(history: list, now: float) -> str:
    """Change against the sample closest to TREND_S ago; empty until one is at least TREND_MIN_AGE_S old."""
    old = [h for h in history if now - h["t"] >= TREND_MIN_AGE_S]
    if not old:
        return ""
    ref = min(old, key=lambda h: abs((now - h["t"]) - TREND_S))
    cur = history[-1]
    parts = []
    for label, key in TRENDS:
        a, b = ref.get(key), cur.get(key)
        if not (ok(a) and ok(b)):
            continue
        d = b - a
        arrow = "↑" if d >= TREND_SHOW_K else "↓" if d <= -TREND_SHOW_K else "→"
        parts.append(f"{label} {arrow}{abs(d):.1f} K")
    return ("30 min: " + "   ".join(parts)) if parts else ""


def load_history(path: Path) -> list:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return [h for h in data.get("history", []) if isinstance(h, dict) and "t" in h]
    except (OSError, ValueError):
        return []


def save_history(path: Path, history: list) -> None:
    tmp = path.with_suffix(".tmp")
    # nan is not valid JSON: store None
    clean = [{k: (x if not (isinstance(x, float) and math.isnan(x)) else None) for k, x in h.items()}
             for h in history]
    tmp.write_text(json.dumps({"history": clean}), encoding="utf-8")
    tmp.replace(path)


def build(env, history: list, now: float) -> tuple[dict, list]:
    v = read_values(env)
    history = update_history(history, now, v)
    data = {
        "custom_1": status_words(v),
        "custom_2": lightning_text(v),
        "custom_3": trend_text(history, now),
    }
    return data, history


def main() -> int:
    out = os.environ.get("DATA_JSON")
    if not out:
        print("DATA_JSON not set", file=sys.stderr)
        return 1
    now = time.time()
    data, history = build(os.environ, load_history(STATE_FILE), now)
    try:
        save_history(STATE_FILE, history)
    except OSError as e:  # trends are optional: still return the status words
        print(f"state file: {e}", file=sys.stderr)
    Path(out).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
