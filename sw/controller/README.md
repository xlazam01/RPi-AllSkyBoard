# allsky-controller

The Pi-side service for the AllSkyCamera controller board. Design and decisions: [DESIGN.md](DESIGN.md).

| Module | Does |
|---|---|
| `policy.py` | Heater duty, fan on/off, lens cover, alarms. Pure logic, tested on the PC. |
| `physics.py` | Dew point (Magnus), sun altitude (NOAA approximation). |
| `sensors.py` | SHT30 (CRC-checked), TSL2591 (auto-gain), MLX90614 / GY-906 IR sky temperature (PEC-checked) and AS3935 lightning (polled, no IRQ line) over smbus2. |
| `hw.py` | GPIO (libgpiod v2), RP1 hardware PWM (sysfs), fan tach RPM, CPU temperature. `FakeBoard` for tests and `--dry-run`. |
| `heartbeat.py` | BCM17 toggling at 4 Hz, only while the policy loop is alive. |
| `mqttlink.py` | Telemetry out, expiring override commands in. Retained commands are ignored. |
| `service.py` | Threads and main loop. Outputs off on SIGTERM. |

## Run

```bash
python -m pytest -q                                  # on the PC (PYTHONPATH=. or pip install -e .)
allsky-controller --once                              # on the Pi: read every sensor once, print JSON
allsky-controller --dry-run -v                        # sensors + MQTT, no GPIO/PWM (before the board exists)
```

Bench test for the focus stepper (indi-allsky drives it in normal use):
`sudo /opt/allsky-controller/venv/bin/python tools/stepper_test.py --deg 90` turns the shaft forward and back.

## Install on the Pi

Copy this folder to the Pi and run `sudo bash deploy/install.sh`. Use `--no-enable` to install without starting the
service. It installs mosquitto (localhost only) and i2c-tools, adds the I²C3 and PWM overlays to `config.txt` (one
reboot needed, in daytime), creates `/opt/allsky-controller/venv` and `/etc/allsky-controller/config.toml`, and
installs the systemd unit. It never reboots.

## Dashboard

`https://<pi>/allsky/dashboard/`: the live image (every 30 s), sensor tiles with a dew-margin colour, 6/24/48 h charts
(temperature and dew points, dew margin, humidity, sky brightness, fan and CPU), status pills (controller live,
watchdog fed, alarms, overrides), the realtime keogram with links to the latest nightly keograms, a gallery of frames
with meteor/trail detections from the last 24 h, and a red night mode. It's a static page
(`deploy/dashboard/index.html`, Chart.js from jsDelivr) that reads `state.json` (every 10 s), `history.json` (one
point a minute, 48 h, kept across restarts) and `events.json` (every minute; `events.py` reads indi-allsky's
database read-only). `dashboard.py` writes all three into `/var/www/html/allsky/dashboard/` (config `[dashboard]`).

`https://<pi>/allsky/dashboard/archive.html`: the night archive. Every indi-allsky session (night or day) with its
timelapse player, keogram and star trails, grouped by month, with a Nights/Days/All filter, deep links
(`#2026-11-24-night`) and the same red night mode. It reads `archive.json`, which `archive.py` builds from
indi-allsky's `video`, `keogram`, `startrail` and `startrailvideo` tables every 10 min (`archive_period_s`).
Files indi-allsky has already expired from disk are left out.

## MQTT

| Topic | Payload |
|---|---|
| `allsky/sensor/{dome,air}/{temp,rh,dewpoint}`, `allsky/sensor/sky/lux` | float, `nan` when invalid |
| `allsky/sensor/sky/{ir_temp,ir_ambient,ir_delta}` | MLX90614 object (sky) and sensor-body °C; delta = sky − body K (clouds: closer to 0) |
| `allsky/sensor/lightning/{count_15min,distance_km}` | AS3935 strikes in the last 15 min; distance of the latest one, `nan` when none or out of range |
| `allsky/controller/{fan/rpm,heater/duty,pi/cpu_temp}` | float |
| `allsky/controller/state` | JSON, retained: all values, outputs, rule sources, overrides, alarms, heartbeat |
| `allsky/controller/online` | `1` / `0` (last will), retained |
| `allsky/controller/cmd/{heater,fan,cover}` | `{"value": 40 / true / "open", "ttl_s": 900}`, `"value": null` cancels |

Example: `mosquitto_pub -t allsky/controller/cmd/cover -m '{"value":"closed","ttl_s":600}'`
