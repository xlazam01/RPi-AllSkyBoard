# AllSkyCamera controller board — hardware overview

Written 2026-11-10 from the imported Copilot design. The board in `hw/` is Copilot review
**068-u1-input-cap** (2026-10-19). It's hand-routed and has a JLC BOM with LCSC codes.
Updated 2026-12-18: one board was assembled by hand and runs in the camera; results are in the [bench log](bench-log.md).
The old design README (`history/copilot-design-readme-059.md`) describes 059/060 and is out of date. This file is
the short version.

## What it is

It's a 65 × 56 mm, 2-layer add-on board that sits on a **Raspberry Pi 5** above a **Waveshare PoE M.2 HAT+ (B)**.
The board's corners are the Pi's four M2.5 mounting holes. A female 2×20 socket (J50) sits on the bottom and has to
be hand-fitted. A large cutout in the middle lets air through to the Pi and PoE HAT. There's no microcontroller. The
Pi does everything over GPIO and I²C, and a discrete hardware watchdog cuts actuator power if the Pi stops supervising.

The camera is a Player One Neptune-C II (IMX464, USB) running under **indi-allsky over INDI**. The architecture is
one Pi-side controller service that owns GPIO/I²C and talks MQTT to indi-allsky.

```
PoE HAT 12 V ──J1── RAW_12V ─┬─ U1 TPS70933 ── SAFE_3V3 ── watchdog logic (HC123 + LVC gates)
                             │                                   │ PERMIT
                             └─ Q1 AO4407A high-side switch ◄────┘
                                   │ SWITCHED_12V
                ┌──────────────────┼──────────────────────┐
           heater J40          fan J41 (+tach)      U30 AP63205 buck → ACT_5V (2 A)
           Q40 low-side PWM    Q41 high-side on/off        ├─ servo J42 (U52 AHCT125 level shift)
                                                           └─ stepper J43 (U53 ULN2003)
Pi I²C1 (GPIO2/3)   → J60 dome SHT30, J62 TSL2591, AS3935 lightning 0x03   (Pi pull-ups)
Pi I²C3 (GPIO14/15) → J61 outside-air SHT30, GY-906 (MLX90614) IR 0x5A   (4.7k on board)
```

## Blocks

| Block | Parts | Notes |
|---|---|---|
| Input | J1 (2-pin 2.54 mm pads), C1–C5 | **No fuse, TVS or reverse-polarity protection** (removed in 057 on purpose). J1 must be keyed. |
| Safe supply | U1 TPS70933 (12 V→3.3 V LDO) | Always on from RAW_12V. Powers only the watchdog logic. |
| Watchdog / PERMIT | U10 74HC123 (390k/10µ ≈ 1.95 s), U13 LVC2G14, U14 LVC1G74, U15/U16/U25 LVC1G08, U19/U21 LVC1G17, R14/C27 qualifier ≈ 8 ms | PERMIT = Pi 3V3 present AND heartbeat timer running AND a real falling heartbeat edge seen since the last fault, then the delay. **No arming**: power comes back by itself once heartbeats resume. |
| Main switch | Q1 AO4407A (P-FET), Q2 AO3400A, D1 10 V gate clamp | One switch for all actuators. If Q1 fails shorted, everything stays powered. |
| Heater (optional) | Q40 AO3400A low-side, J40 JST-PH 2-pin | **Fitted 2026-12-16:** 12 V / 6 W heater (about 0.5 A), PWM 1 kHz. It was optional (decision 2026-11-10) until it was installed. Duty follows the outside-air dew margin, closed loop on the dome air (see `sw/controller/DESIGN.md`). No thermal cutoff. |
| Fan | Q41 AO4407A high-side + Q42, J41 Molex KK 3-pin, tach via Q43 | Noctua NF-A6x25 FLX, on/off only. Tach reaches the Pi **inverted**. |
| 5 V actuators | U30 AP63205 buck, L1 4.7 µH, C30–C33 | Feeds the servo and stepper only, never the Pi. |
| Servo | U52 SN74AHCT1G125 (3.3→5 V), J42 3-pin 2.54 | JX PDI-2205MG. |
| Focus stepper | U53 ULN2003, J43 JST-XH 5-pin | Stock 28BYJ-48 plug, unipolar. Coil order 1-2-3-4 = BCM 16/20/21/26 verified on the bench (2026-12-14). |
| Sensors | J60/J61/J62 JST-PH 4-pin: 1 GND, 2 3V3, 3 SDA, 4 SCL; 100 Ω series + 100 n each | Check the pin order against your own sensor modules. The AS3935 and the GY-906 have no connector of their own: they share I²C1 and I²C3. All run on the Pi's 3V3. |

91 parts. The JLC BOM is 23 lines: 9 Basic, 14 Extended. Parts cost about 4.8 USD per board.

## GPIO map (from the 068 netlist)

| Function | BCM | J50 pin | Software note |
|---|---:|---:|---|
| Heartbeat | 17 | 11 | Needs real edges well inside about 1.95 s (HC123 RC tolerance applies). Toggle at 2–5 Hz. |
| Heater PWM | 18 | 12 | RP1 PWM0 ch2. |
| Servo PWM | 19 | 35 | RP1 PWM0 ch3. 50 Hz, 1–2 ms. |
| Fan request | 5 | 29 | High = on. |
| Fan tach | 24 | 18 | Inverted open-drain pull-up to 3V3. 2 pulses per turn. |
| Stepper coils 1/2/3/4 | 16/20/21/26 | 36/38/40/37 | Through the ULN2003. |
| I²C1 dome + light | 2/3 | 3/5 | `/dev/i2c-1` |
| I²C3 outside air | 14/15 | 8/10 | `dtoverlay=i2c3-pi5,pins_14_15`. **Uses the UART0 console pins.** |

The Pi's 5 V pins (2/4) and ID EEPROM pins (27/28) are not connected. All actuator inputs have pull-downs, so they're
off while the Pi boots.

## My assessment

**What's good:** the board is small and laid out sensibly. It uses the Pi's own holes and puts the connectors on the
edges. Actuator power is cut by hardware, not only by software. The two same-address SHT30s sit on separate buses,
so there's no mux. The BOM is fully coded for JLC.

**Open before ordering boards** (list of 2026-11-10; not re-checked since the first board):
1. **L1 footprint vs. part:** the BOM orders FXL0530-4R7-M (C177246), but the board still uses the Bourns SRP5030T
   footprint. Check the land pattern against the datasheet, or pick an inductor that fits the footprint.
2. **J1 isn't keyed**, and the design depends on that because there's no polarity protection. Either fit a keyed
   connector (JST-XH/VH 2-pin) or bring back a cheap reverse-polarity P-FET or a polyfuse. Recommended: put back a
   PTC or eFuse at least. The PoE HAT's 12 V rail runs straight into the board and the Pi stack.
3. DRC clean-up: 13 tracks not centred on vias, TP30/L1 courtyard overlap, two silk-on-silk and two silk-on-copper
   findings near J1/TP30, and the J50 pin 1 stub.
4. JLC pick-and-place file with rotation corrections (never generated). Connector MPNs are still TBD.
5. Choose the real sensor modules and match the J60–J62 pin order (or make adapter cables).

**Risks to check on the bench (not show-stoppers):**
- **Power budget:** the PoE HAT gives 25 W total. Without the heater, the fan (about 1 W) and the motion buck leave
  roughly 12–13 W for the Pi 5, SSD and USB camera. That's comfortable. With the 6 W heater (fitted 2026-12-16) it drops to
  about 6–7 W at 100 % duty, which is tight: measure it (not done yet).
- **Dew without a heater:** the Pi's heat only reaches the dome if warm air gets there. Check where the dome sits
  relative to the Pi, and whether the fan should push air towards it. The dome SHT30 (temperature and humidity → dew
  point) tells you whether a heater is needed.
- If the heater FET fails shorted, the heater stays on until PERMIT drops. There's no thermal fuse.
- The watchdog cut-off was tested with the fan (bench log, 2026-11-10): no heartbeat, and the fan stops within 4 s. A real Pi
  crash and the timing on a scope haven't been tested.
- I²C3 on GPIO14/15 costs you the serial console, so debugging is over SSH/network only.

**Repository state:** the Copilot workflow (Python circuit generator → generated KiCad, 68 sealed review snapshots,
hash audits) stopped matching reality at 066, when routing was done by hand. `circuit.py` doesn't know about C5, so
regenerating would lose work. From now on the **native KiCad project in 068 is the source of truth**. The generator,
validators and old snapshots are history.
