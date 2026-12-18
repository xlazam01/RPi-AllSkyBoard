"""Configuration: defaults here, overrides from a TOML file (/etc/allsky-controller/config.toml)."""

from __future__ import annotations

import copy
import tomllib
from pathlib import Path

# GPIO numbers are BCM, from the board netlist (docs/hardware-overview.md).
DEFAULTS: dict = {
    "site": {"latitude": 51.48, "longitude": 0.0},  # Greenwich: set your own in config.toml
    "gpio": {
        "chip_label": "pinctrl-rp1",  # Pi 5 RP1 header GPIO
        "heartbeat": 17,
        "fan_request": 5,
        "fan_tach": 24,
    },
    "pwm": {
        "chip": "auto",  # "auto" = the RP1 PWM0 block (…1f00098000.pwm), or a path /sys/class/pwm/pwmchipN
        "heater_channel": 2,  # GPIO18
        "servo_channel": 3,  # GPIO19
        "heater_period_ns": 1_000_000,  # 1 kHz
    },
    "i2c": {
        "dome_bus": 1, "dome_sht30": 0x44,
        "light_bus": 1, "tsl2591": 0x29,
        "air_bus": 3, "air_sht30": 0x44,
        "ir_bus": 3, "mlx90614": 0x5A,  # GY-906 IR sky thermometer
        "lightning_bus": 1, "as3935": 0x03,
        "as3935_afe": "outdoor",  # AFE gain: "outdoor" or "indoor" (more sensitive, for bench tests)
        "as3935_tun_cap": 0,  # antenna tuning, REG0x08[3:0] (8 pF steps); the module's label value if it has one
    },
    "loop": {
        "policy_period_s": 1.0,
        "sensor_period_s": 10.0,
        "heartbeat_hz": 4.0,
        "alive_timeout_s": 1.5,  # heartbeat stops when the policy loop hasn't ticked for this long
        "sensor_fail_limit": 3,  # consecutive failed reads before a value becomes invalid
    },
    "heater": {
        "enabled": False,  # 6 W / 12 V heater on J40 fitted 2026-12-16; the Pi config enables it
        "margin_off_k": 5.0,  # temp - dew point (outside air or dome, the smaller) at or above this: 0 %
        "margin_full_k": 1.0,  # at or below this: 100 %
        "dome_lift_off_k": 10.0,  # dome air - outside dew point at or above this: the air demand is 0 %
        "dome_lift_full_k": 6.0,  # at or below this: the full air demand
        "fallback_duty": 0.0,  # duty when both the air and the dome sensor are invalid
        "max_duty": 100.0,
    },
    "fan": {
        "cpu_on_c": 65.0,
        "cpu_off_c": 58.0,
        "dew_margin_on_k": 3.0,  # dome dew margin below this turns the fan on to move warm air
        "dew_margin_off_k": 4.0,
        "pulses_per_rev": 2,
        "min_rpm": 300.0,  # below this while on (after spin-up): alarm
        "spinup_s": 10.0,
    },
    "cover": {
        "enabled": True,
        "close_sun_alt_deg": -3.0,  # closed when the sun is above this
        "hysteresis_deg": 0.5,
        "open_us": 1000,
        "closed_us": 2000,
        "period_us": 20000,
        "drive_s": 1.5,  # pulses are sent this long after a move, then stopped
    },
    "mqtt": {
        "host": "localhost",
        "port": 1883,
        "username": "",
        "password": "",
        "base": "allsky",
        "default_ttl_s": 900,
        "max_ttl_s": 86400,
    },
    "dashboard": {
        "enabled": True,
        "dir": "/var/www/html/allsky/dashboard",  # served by Apache at /allsky/dashboard/
        "history_hours": 48,
        "history_period_s": 60,
        # sky events (keograms, meteor detections) from indi-allsky, read-only
        "indi_db": "/var/lib/indi-allsky/indi-allsky.sqlite",
        "indi_images_dir": "/var/www/html/allsky/images",
        "indi_images_url": "/indi-allsky/images",
        "events_period_s": 60,
        "archive_period_s": 600,  # archive.json: timelapses, keograms, star trails per session
    },
}


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        if k not in out:
            raise KeyError(f"unknown config key: {k}")
        if isinstance(out[k], dict):
            if not isinstance(v, dict):
                raise TypeError(f"config key {k} must be a table")
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load(path: str | Path | None) -> dict:
    """Defaults merged with the TOML file, if it exists. Unknown keys are an error (typos fail loudly)."""
    if path is None or not Path(path).exists():
        return copy.deepcopy(DEFAULTS)
    with open(path, "rb") as f:
        return _merge(DEFAULTS, tomllib.load(f))
