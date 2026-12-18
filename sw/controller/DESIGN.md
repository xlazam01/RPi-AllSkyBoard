# allsky-controller — design (draft 2026-11-10)

One Python service on the all-sky Pi. It owns the controller board, keeps the hardware watchdog alive, and talks to
indi-allsky over a local MQTT broker. The board facts (GPIO map, watchdog timing) come from
[../../docs/hardware-overview.md](../../docs/hardware-overview.md).

## Decisions (user, 2026-11-10)

- **The service owns the heater and fan policy.** indi-allsky only displays the values. MQTT commands override the
  policy for a limited time.
- **indi-allsky drives the focuser natively** (`focuser_28byj`). The service never claims BCM 16/20/21/26.
- **The servo is a lens cover:** open at night, closed in daytime. The service computes the sun altitude itself
  (configured lat/lon) so the cover still closes when indi-allsky is down. An MQTT command opens or closes it for a
  limited time.
- **Sensors are wired straight to the Pi today,** so the sensor code can be tested before the board exists. Probe on
  2026-11-10: the **TSL2591 answers on I²C1 at 0x29**. The **outside-air SHT30 is on I²C3 (GPIO14/15) at 0x44**
  and reads correctly (CRC OK, 27.6 °C / 36 %RH indoors) once its SDA/SCL were swapped back and the I²C3 overlay was
  loaded at runtime (`dtoverlay i2c3-pi5 pins_14_15`, not persistent until `install.sh` puts it in config.txt).
  There's no dome SHT30 yet (nothing at 0x44/0x45 on I²C1).

## What indi-allsky can and can't do (checked in its source on the Pi, `indi_v2025.08.1-145`)

| Need | indi-allsky native | Consequence |
|---|---|---|
| Dome SHT30 + TSL2591 on I²C1 | Yes, but its drivers always open `board.I2C()` = bus 1 | Fine for bus 1, but then two processes share the bus |
| Outside-air SHT30 on **I²C3** | **No**, there's no way to choose the bus | The service has to read it |
| Sensor values from outside | `MqttBrokerSensor`: up to 5 float topics per sensor slot | The service publishes plain floats; indi-allsky shows them, graphs them and uses them in overlays |
| Freshness of MQTT values | **None**: the last value stays forever | The service publishes `nan` when a reading is invalid, so a value never looks valid by accident |
| Heater / fan over MQTT | `DewHeaterMqtt*`, `FanMqtt*` publish retained `{"state": 0..100}` | Usable, but the requests have no timestamp or expiry |
| 28BYJ-48 focuser | `focuser_28byj`: drives 4 GPIO pins directly, with a focuser UI | It can drive J43 (BCM 16/20/21/26) itself |
| Servo | Nothing | Service only |
| Hardware watchdog heartbeat | Nothing | Service only |

The Pi today: indi-allsky has `A = SHT3x (i2c)` and `B = TSL2591 (i2c)` configured. Moving the sensors to the
service means switching those slots to the MQTT broker sensor.

## Service responsibilities

```
            ┌────────────── allsky-controller (systemd, user allsky) ──────────────┐
I²C1 ──────►│ sensor loop 10 s: dome SHT30, TSL2591 │ outside SHT30 ◄── I²C3        │
            │   → dew point, validity, age                                         │
GPIO24 ────►│ fan tach (edge events) → RPM                                         │
            │ policy loop 1 s: heater duty, fan on/off   ◄── MQTT overrides (expiring) │
GPIO18 ◄────│ heater PWM (hardware PWM0 ch2)                                       │
GPIO5  ◄────│ fan request                                                          │
GPIO19 ◄────│ lens cover servo (PWM0 ch3, 50 Hz): sun altitude + MQTT override    │
GPIO17 ◄────│ heartbeat thread 4 Hz, only while the policy loop is alive (<1 s)    │
            └──────► MQTT localhost: allsky/controller/... ──► indi-allsky (display) │
```

1. **Heartbeat (the safety core).** A dedicated thread toggles BCM17 at 4 Hz, well inside the HC123's ~1.95 s. It
   only toggles while the policy loop has ticked within the last second. A hung service, a Python exception, a
   kernel hang or a reboot stops the edges, and the board drops SWITCHED_12V by itself. On a clean stop the service
   sets all outputs low first, then stops the heartbeat. MQTT traffic never drives the heartbeat.
2. **Sensors.** Every 10 s: SHT30 single-shot high repeatability with a CRC check, and TSL2591 with auto-gain (lux;
   SQM is approximate). It computes the dew point (Magnus formula). Each value carries a timestamp. After 3 failed
   reads in a row the value becomes `nan` and is marked invalid.
3. **Heater (6 W on J40, fitted 2026-12-16).** The service decides on its own, closed loop on the dome air:
   - *Demand* from the outside air (outside SHT30): 0 % at a dew margin of +5 K, 100 % at +1 K. The dome glass sits
     near outside temperature, so this is the fog risk.
   - *Feedback* from the dome air (dome SHT30): the demand is scaled by the dome air's lift above the outside dew
     point, 1 at +6 K or less, 0 at +10 K or more (`dome_lift_full_k`, `dome_lift_off_k`). The heater can't change
     the outside air, so the demand alone ran 100 % for hours (2026-12-16: dome air 22 K above outside, camera
     sensor +5 K); with the feedback the duty settles where the Pi's heat plus the heater hold the dome air.
   - The dome's own dew margin (same 5 K / 1 K ramp) is a second demand; the larger one wins.
   - Dome sensor invalid → the outside-air demand runs open loop; both invalid → a fixed safe duty (default 0 %).
   The default config has `heater.enabled = false`; the Pi config enables it.
4. **Fan.** On when the Pi CPU is above a threshold (e.g. 65 °C), or to move warm air to the dome when the dew
   margin is low. RPM comes from the tach (inverted, 2 pulses per turn). **Fan requested on but 0 RPM** = fan fault
   *or* PERMIT is low. This is the only feedback the Pi gets about the board's watchdog, so it's reported as an alarm.
5. **Lens cover (servo).** Two calibrated positions (`open_us`, `closed_us` pulse widths). Closed when the sun is
   above a threshold (default −3°), open below it, re-evaluated every minute. An MQTT command opens or closes it
   for a limited time. After each move the service sends pulses for ~1 s and then stops them (no buzzing or
   holding current). If PERMIT drops, the cover stays where it is.
6. **Overrides.** MQTT commands for heater/fan/servo carry an expiry (default 15 min); retained commands are
   ignored after a restart. Without a valid override the local policy runs.

## MQTT

A local **mosquitto** broker, listening on localhost only (1883, no TLS: it never leaves the Pi). indi-allsky is
pointed at `localhost:1883`, TLS off.

| Topic | Payload | Direction |
|---|---|---|
| `allsky/sensor/dome/temp`, `…/dome/rh`, `…/dome/dewpoint` | float or `nan` | service → |
| `allsky/sensor/air/temp`, `…/air/rh`, `…/air/dewpoint` | float or `nan` | service → |
| `allsky/sensor/sky/lux` | float or `nan` | service → |
| `allsky/controller/fan/rpm`, `…/heater/duty`, `…/pi/cpu_temp` | float | service → |
| `allsky/controller/state` | JSON: all values + ages, outputs, alarms, version | service → (retained) |
| `allsky/controller/cmd/{heater,fan,servo}` | JSON `{"value": …, "ttl_s": 900}` | → service |

In indi-allsky: two MQTT broker sensor slots (up to 5 topics each) cover the 7 sensor values plus fan RPM and CPU
temperature.

## Focuser

**indi-allsky drives the stepper natively** (`focuser_28byj`, pins D16/D20/D21/D26 in coil order 1-2-3-4 =
BCM 16/20/21/26) and provides the focuser UI. The service never claims those four lines. The stepper only moves
while PERMIT is high, which is the case whenever the service is healthy.

## Pi changes needed (one reboot, in daytime)

- `dtoverlay=i2c3-pi5,pins_14_15` (outside-air bus). It takes over the UART console pins.
- Hardware PWM on GPIO18/19: `dtoverlay=pwm-2chan,pin=18,func=2,pin2=19,func2=2`. **Check on the Pi 5** that
  both RP1 channels get independent periods (heater ~1 kHz, servo 50 Hz). If not, use software PWM for the heater.
- `apt install mosquitto i2c-tools`, and a venv for the service (`gpiod`, `smbus2`, `paho-mqtt`).
- indi-allsky: switch sensor slots A/B to the MQTT broker sensor and set MQTT to `localhost:1883` without TLS.

## Code layout (`sw/controller/`)

```
allsky_controller/   hw.py (gpiod, PWM, I²C), sensors.py (SHT30, TSL2591), policy.py (pure logic),
                     mqtt.py, heartbeat.py, service.py (main), config.py
tests/               policy and sensor-decoding tests with fake hardware (run on the PC)
deploy/              allsky-controller.service, config.toml example, install.sh (rsync + venv + systemd)
```

`policy.py` takes no hardware: values in, outputs out, so all decisions can be tested on the PC. Deploying = `rsync`
to the Pi + `systemctl restart`, only while it isn't capturing.

## Bench order once the board exists

1. Board powered from a lab supply, Pi off: SWITCHED_12V must stay off.
2. Service running: SWITCHED_12V on within ~10 ms of the first edges. `kill -STOP` on the service: off within ~2 s.
3. Each output with a dummy load, the fan tach, the sensors on both buses, then the servo and focuser.
4. Full load from PoE: Pi + camera capture + fan + motion, measuring the 12 V and 5 V rails.
