# RPi-AllSkyBoard

An outdoor all-sky camera built on a **Raspberry Pi 5** with a Waveshare PoE M.2 HAT+ (B) and a Player One Neptune-C II
camera, running [indi-allsky](https://github.com/aaronwmorris/indi-allsky). One Ethernet cable brings power and data to the roof.
This repo holds the controller board and the Pi-side software. **The printed enclosure is not part of it**, see [Enclosure](#enclosure).

![Board top](docs/img/board-top.png)

## What is in it

- **Controller board**, 65 x 56 mm, on the Pi's 40-pin header and powered by the PoE HAT's 12 V. It drives a 12 V / 6 W dome heater
  (PWM), a fan with RPM readout, a focus stepper (28BYJ-48) and a servo output. A hardware watchdog cuts all actuator power if the Pi
  stops sending its heartbeat.
- **Sensors:** SHT30 in the dome and outside, TSL2591 light, MLX90614 infrared sky temperature, AS3935 lightning.
- **Controller service** for the Pi: owns GPIO and I2C, sends the heartbeat, runs the heater from the dew margin, talks MQTT.

## Layout

| Folder | Contents |
|---|---|
| `hw/` | KiCad 10 project `allsky_controller.kicad_pro`, project-local libraries in `hw/libraries/`, BOM and JLC BOM |
| `docs/` | [hardware-overview.md](docs/hardware-overview.md) (start here: blocks, GPIO map, open issues), [bench log](docs/bench-log.md), requirements, research, [datasheet links](docs/datasheets.md), design history |
| `sw/` | [controller service and indi-allsky configuration](sw/README.md) |
| `release/` | fabrication outputs per board version (none yet) |

## Status (2026-12-18)

- One camera is built and running on a roof. Sensors, fan, watchdog cut-off, focus stepper and heater work on it; the results are in the
  [bench log](docs/bench-log.md).
- Not tested: the servo output (no dome cover is fitted), the heater's effect on a wet or frosted dome, summer heat.
- The board has no input fuse, TVS or reverse-polarity protection and the heater has no thermal cut-off. Read
  [hardware-overview.md](docs/hardware-overview.md) before building one.
- Set your own site in `/etc/allsky-controller/config.toml`; the default is Greenwich.

## Enclosure

![Enclosure without the pipe and the dome](docs/img/enclosure.png)

Printed in PETG, inside a 100 mm vent pipe, under a Telesin GoPro diving dome. The black plate around the lens hides the white parts
from the dome's reflections and is also the focus gear.

The enclosure files and a build guide are not published. I'm thinking of a print-and-build pack for about 15 EUR. If you'd want it, or an
assembled board, open an issue and tell me which. If hardly anyone asks, the files come here under the hardware licence instead.

## Support

The board and the software are free and open source. If they saved you a weekend, tips go into the next build:
[ko-fi.com/curlycz](https://ko-fi.com/curlycz)

## Licences

- Software (`sw/`): GPL-3.0-or-later, see [LICENSE](LICENSE).
- Hardware design files (`hw/`) and documentation (`docs/`): CERN-OHL-S-2.0, see [LICENSE-HARDWARE](LICENSE-HARDWARE).
- The symbols and footprints in `hw/libraries/` come from the KiCad libraries and keep their own licence (CC-BY-SA 4.0 with the KiCad
  exception).
- The enclosure picture is not covered by these licences. indi-allsky is a separate project with its own licence.

## History

The board was first designed with GitHub Copilot and a Python circuit generator, then routed by hand in KiCad. Some documents mention
review snapshots from that time; they are not in this repo.
