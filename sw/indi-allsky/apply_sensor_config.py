"""Point indi-allsky's sensors and charts at the allsky-controller MQTT topics, turn on meteor detection, and set the
focuser to the 28BYJ-48 on J43.

Run on the Pi with indi-allsky's own python:
    cd ~/indi-allsky
    ./virtualenv/indi-allsky/bin/python3 config.py dump > /tmp/cfg.json
    python3 apply_sensor_config.py /tmp/cfg.json /tmp/cfg-new.json
    ./virtualenv/indi-allsky/bin/python3 config.py load -c /tmp/cfg-new.json --force
Revert with `config.py list` and `config.py revert --id <previous id>`.

Slot map (indi-allsky reserves sensor_user_0..9):
  A "Dome / outside"  sensor_user_10..14
  B "Sky / system"    sensor_user_20..24
  C "IR / lightning"  sensor_user_30..34
  D "Controller"      sensor_user_40..41
"""

import json
import sys

BASE = "allsky"
A_TOPICS = ["sensor/dome/temp", "sensor/dome/rh", "sensor/dome/dewpoint", "sensor/air/temp", "sensor/air/rh"]
B_TOPICS = ["sensor/air/dewpoint", "sensor/sky/lux", "sensor/sky/sqm", "controller/fan/rpm", "sensor/dome/dew_margin"]
C_TOPICS = ["sensor/sky/ir_temp", "sensor/sky/ir_ambient", "sensor/sky/ir_delta", "sensor/lightning/count_15min",
            "sensor/lightning/distance_km"]
D_TOPICS = ["controller/heater/duty", "controller/pi/cpu_temp"]

SLOTS = {name: f"sensor_user_{10 + i}" for i, name in enumerate(
    ["dome_temp", "dome_rh", "dome_dew", "air_temp", "air_rh"])}
SLOTS |= {name: f"sensor_user_{20 + i}" for i, name in enumerate(
    ["air_dew", "sky_lux", "sky_sqm", "fan_rpm", "dew_margin"])}
SLOTS |= {name: f"sensor_user_{30 + i}" for i, name in enumerate(
    ["ir_sky", "ir_ambient", "ir_delta", "lightning_count", "lightning_km"])}
SLOTS |= {name: f"sensor_user_{40 + i}" for i, name in enumerate(["heater_duty", "cpu_temp"])}

CHARTS = ["dome_temp", "dome_dew", "dew_margin", "air_temp", "air_rh", "sky_sqm", "sky_lux", "fan_rpm", "air_dew"]


def apply(c: dict) -> dict:
    t = c["TEMP_SENSOR"]
    t.update({
        "A_CLASSNAME": "mqtt_broker_sensor",
        "A_LABEL": "Dome/Outside",
        "A_PIN_1": ",".join(f"{BASE}/{x}" for x in A_TOPICS),
        "A_USER_VAR_SLOT": "sensor_user_10",
        "B_CLASSNAME": "mqtt_broker_sensor",
        "B_LABEL": "Sky/System",
        "B_PIN_1": ",".join(f"{BASE}/{x}" for x in B_TOPICS),
        "B_USER_VAR_SLOT": "sensor_user_20",
        "C_CLASSNAME": "mqtt_broker_sensor",
        "C_LABEL": "IR/Lightning",
        "C_PIN_1": ",".join(f"{BASE}/{x}" for x in C_TOPICS),
        "C_USER_VAR_SLOT": "sensor_user_30",
        "D_CLASSNAME": "mqtt_broker_sensor",
        "D_LABEL": "Controller",
        "D_PIN_1": ",".join(f"{BASE}/{x}" for x in D_TOPICS),
        "D_USER_VAR_SLOT": "sensor_user_40",
        # the local mosquitto: localhost only, no TLS, no login
        "MQTT_TRANSPORT": "tcp",
        "MQTT_HOST": "localhost",
        "MQTT_PORT": 1883,
        "MQTT_USERNAME": "",
        "MQTT_TLS": False,
    })
    for i, name in enumerate(CHARTS, start=1):
        c["CHARTS"][f"CUSTOM_SLOT_{i}"] = SLOTS[name]
    # Meteor / trail detection (Hough lines on each frame). Set DETECT_MASK to a mask image (white = sky) once the
    # camera is outside, so the horizon and obstructions don't trigger it. DETECT_DRAW stays off (config v11): it
    # is a set-up overlay (ADU ROI box, keogram meridian, upside-down "MARK DETECTIONS ENABLED" label).
    c["DETECT_METEORS"] = True
    c["DETECT_DRAW"] = False
    # Focus stepper on J43 (ULN2003): coils 1-2-3-4 = BCM 16/20/21/26, verified 2026-12-14. Never indi-allsky's
    # default pins: D17 is the watchdog heartbeat. Only the web app's focus page opens these lines, per move.
    c["FOCUSER"].update({
        "CLASSNAME": "blinka_focuser_28byj_64",
        "GPIO_PIN_1": "D16",
        "GPIO_PIN_2": "D20",
        "GPIO_PIN_3": "D21",
        "GPIO_PIN_4": "D26",
    })
    return c


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    with open(src, encoding="utf-8") as f:
        cfg = json.load(f)
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(apply(cfg), f, indent=4)
    print("TEMP_SENSOR A:", cfg["TEMP_SENSOR"]["A_PIN_1"])
    print("TEMP_SENSOR B:", cfg["TEMP_SENSOR"]["B_PIN_1"])
    print("TEMP_SENSOR C:", cfg["TEMP_SENSOR"]["C_PIN_1"])
    print("TEMP_SENSOR D:", cfg["TEMP_SENSOR"]["D_PIN_1"])
    print("CHARTS:", cfg["CHARTS"])
    print("FOCUSER:", cfg["FOCUSER"])
