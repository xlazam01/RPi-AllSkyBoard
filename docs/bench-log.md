# Bench log

## 2026-11-10 — first board on the Pi (hand-assembled)

Setup: board on the Pi 5 header, 12 V from the PoE HAT on J1, NF-A6x25 FLX on J41. Tests run with
`allsky_controller` (`Heartbeat`, `TachCounter`) from `/opt/allsky-controller`.

| Finding | Result |
|---|---|
| Fan request with no heartbeat | Fan off, as designed (fan 12 V and tach pull-up sit behind PERMIT). |
| SAFE_3V3 at 0.8 V, PERMIT low | **U13 (SN74LVC2G14) was fitted rotated** and loaded the rail. Re-soldering brought SAFE_3V3 to 3.3 V, but U13 was damaged (output stuck at 0.1 V). **Replaced:** works. |
| R10 (watchdog timing) | **100k fitted instead of 390k 1 %.** Timeout is about 0.5 s instead of about 1.95 s. The heartbeat at 4 Hz still holds PERMIT, but with little margin. **Fit 390k (LCSC C163467).** |
| Fan + tach, heartbeat 4 Hz | 0 RPM off; fan on: 1890 → 2690 RPM spin-up, ~2700 steady. 10 Hz heartbeat: ~2720. |
| Watchdog cut-off | Heartbeat stopped with the fan request still on: 1280 RPM after 2 s, 0 after 4 s. **PERMIT drops by itself.** |
| Sensors | Dome SHT30 on I²C1 and outside-air SHT30 on I²C3 read with good CRC (27.8 °C / 36.6 % and 25.4 °C / 39.9 % indoors). TSL2591 answers at 0x29. |

The current build has **no servo and no stepper** fitted, and no heater. The Pi config has `cover.enabled = false`
and `heater.enabled = false`.

Not tested yet: heater output, servo (hardware PWM on GPIO19), stepper, the 5 V buck under load, and timing of the
cut-off with a scope.

## 2026-12-13 — AS3935 and GY-906 added

Setup: AS3935 lightning module added to I²C1 (with the dome SHT30 and the TSL2591), GY-906 (MLX90614 IR
thermometer) added to I²C3 (with the outside-air SHT30). Pi freshly booted, controller service running.

| Finding | Result |
|---|---|
| I²C1 scan (`i2cdetect -a -r 1`) | 0x03 AS3935, 0x28/0x29 TSL2591 (it answers on both), dome SHT30 0x44 (seen with quick-write probe). |
| AS3935 registers | 0x00 = 0x24 (indoor AFE gain, powered up), 0x01 = 0x22, 0x02 = 0xC2, 0x07 = 0x3F (no storm in range): power-on defaults, **reads fine**. |
| Dome SHT30 / TSL2591 via the controller | 26.8 °C / 40.0 %, 0.021 lux (dark room) — published on MQTT as before. |
| I²C3 scan, first try | **No device answered**: neither the GY-906 nor the outside-air SHT30. SDA3/SCL3 idle high (bus not stuck), controller logged `air read failed: [Errno 121]` (NACK). Cleared by a fix on the J61 wiring (Pi rebooted). |
| I²C3 after the J61 fix | Outside-air SHT30 at 0x44 again, controller publishes 27.1 °C / 41.5 % on MQTT. |
| GY-906 (MLX90614) | **Invisible to `i2cdetect`** (neither quick-write nor read-byte probe), but answers SMBus word reads at 0x5A and at the catch-all 0x00. EEPROM 0x0E = 0xBE5A (address 0x5A). Ta 26.3 °C, To 27.3 °C indoors, stable over 5 reads. Read it with `i2cget -y 3 0x5a 0x06 w` (Ta) / `0x07 w` (To): T = raw × 0.02 − 273.15. |

Controller support added the same day: `allsky-controller --once` reads all five sensors (AS3935 RCO calibration
passes with the outdoor AFE gain), and the service publishes `sensor/sky/ir_*` and `sensor/lightning/*` on MQTT.
The GY-906 reads sky ≈ body (delta ≈ 0 K) indoors, as expected under a ceiling.

## 2026-12-16 — 6 W heater on J40

Setup: 12 V / 6 W heater on J40 (Q40, hardware PWM0 ch2 on GPIO18, 1 kHz), controller service running.
Enabled in the Pi config (`heater.enabled = true`) and deployed at night (outside 1.7 °C, 96 % RH).

| Finding | Result |
|---|---|
| Automatic duty | 100 % from the outside-air margin (0.5 K, source `dew_air`); the dome SHT30 read 16.5 °C with a 13 K margin, so the old dome-only rule would have left the heater off. |
| PWM | `pwm2` enabled, period 1 000 000 ns, duty 1 000 000 ns; `pinctrl get 18` = PWM0_CHAN2. |
| MQTT override | `cmd/heater {"value": 40}` → duty 400 000 ns; `{"value": null}` → back to 100 %. |

After an hour at 100 % (21:11–22:20) the dome air rose from 16–17 °C to 23–25 °C (22 K above the outside air;
the Pi alone had held it about 15 K above) and the camera sensor from about 30 °C to 35–36 °C. The outside margin
can't respond to the heater, so it would have stayed at 100 % all night. Since 22:20 the demand is scaled by the
dome air's lift above the outside dew point (full at ≤ 6 K, none at ≥ 10 K): the duty dropped to 0 % at once
(lift 22 K, source `dome_lift`).

Not measured yet: heater current, the 12 V rail and the PoE budget with the heater at 100 %; whether the dome
glass stays clear with the Pi's heat alone.

## 2026-12-14 — focus stepper on J43

Setup: stock 28BYJ-48 on J43 (U53 ULN2003, 5 V from the actuator buck), controller service running (PERMIT high).
Test: `sw/controller/tools/stepper_test.py` (gpiod, the half-step sequence of indi-allsky's `focuser_28byj`).

| Finding | Result |
|---|---|
| Coil order | BCM 16/20/21/26 = coils 1-2-3-4 turns the shaft: 1024 half-steps (90°) forward and back, 2 ms per half-step, 2.1 s each way. Run twice. |
| Backlash | Clearly visible on reversal, manageable for focusing. |
| After the move | All four lines low, coils de-energised. |

indi-allsky focuser enabled the same day (config version 13, `blinka_focuser_28byj_64` on D16/D20/D21/D26; its
default pins include the heartbeat GPIO17). A 90° cw and ccw move through `IndiAllSkyFocuserInterface` (the web
app's path) took 5.2 s each way; the heartbeat kept running and the lines ended low.
