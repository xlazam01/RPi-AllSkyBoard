# Layout review: 067-review-fixes

Date 2026-10-19. Input: the board in 066-human-routed-stitching after your fixes (SHA-256 0494900e906c...fb664 at the time of copying). Schematic unchanged; `erc.json` carried over, not re-run. The 066 review hashes are superseded because you edited that board after the 066 review.

## 1. Added in this version

| Item | Result |
| --- | --- |
| Inductor L1 | **cjiang FXL0530-4R7-M, JLCPCB C177246.** Checked on jlcpcb.com 2026-10-19: Extended, Economic and Standard assembly, 5.4 x 5.2 mm, 4.7 uH 20 %, Isat 5 A, Irms 4.5 A, DCR 60 mOhm, stock 109,871. Needs Isat >= 3.5 A, Irms >= 2.7 A, DCR < 100 mOhm: met. Rejected: Bourns SRP5030T-4R7M (C2045677, the footprint's namesake) has stock 2 and a listed DCR of 4.6 mOhm that looks like a listing error. Recorded in `bom.csv`; the schematic value and the board footprint were not changed. **Open:** the board still carries the Bourns SRP5030T land pattern; compare it with the FXL0530 datasheet before release. |
| Test point labels (F.Silk) | TP1 `12VSW`, TP2 `3V3S` (SAFE_3V3), TP3 `GND`, TP10 `HB` (PI_HEARTBEAT), TP12 `3V3` (PI_3V3), TP13 `PERMIT`, TP30 `5V`. Placed 1.2 to 3.1 mm from each pad; TP1 and TP3 labels are the furthest (2.5 and 3.1 mm) because the pads sit in dense areas. |
| 3V3 on the Pi connector | Accepted by you: the Pi supplies it, no routing needed. |

## 2. Check of the review-066 findings

| # | Finding in 066 | State in your board | Evidence |
| --- | --- | --- | --- |
| 1 | U1 (TPS70933) has no local 12 V input capacitor | **Not fixed.** Nearest `RAW_12V` capacitor to U1 pin 1 is still C4, 49.2 mm away; no capacitor was added | pad-to-pad distance scan |
| 2a | J50 pin 1 (3V3) not connected | **Waived.** One DRC "unconnected" remains: the 1.12 mm `PI_3V3` stub at J50 pin 1 (123.65, 80.5) against the `PI_3V3` track at (130.63, 85.03). Consider deleting the stub so DRC is clean | `drc.json` |
| 2b | GND zone missing connection, 1.4 mm2 F.Cu island | **Fixed.** DRC item gone; F.Cu fill islands are now 5 and each holds GND vias | `drc.json`, fill scan |
| 3a | `BUCK_SW` 0.2 mm wide | **Fixed.** 5.6 mm at 0.6 mm | track scan |
| 3b | U30 and Cin/Cout GND pads use thermal reliefs | **Not fixed.** Zone pad connection is still "thermal", no per-pad override on U30, C30, C32, C33, C52, C2 | pad/zone properties |
| 3c | Cin C30 3.4 mm from U30 VIN | **Unchanged** (U30 and C30 not moved) | placement scan |
| 4 | ACT_5V via cluster: 3 hole-to-hole errors | **Partly fixed.** `hole_to_hole` errors are gone (vias now at 153.7/123.3, 153.0/124.1, 153.0/123.3, 153.7/124.0), but there are still 4 vias and `track_not_centered_on_via` rose from 4 to 13: 11 on `ACT_5V` at these vias (track ends 0.1 to 0.2 mm off the via centres) plus the 2 unchanged `SAFE_3V3` ones at (143.52, 84.38) | `drc.json` |
| 5 | U52 bypass capacitor 15.6 mm away | **Fixed.** C56 is now 2.0 mm from U52 pin 5 | distance scan |
| 6 | 3 dangling track stubs | **Fixed.** 0 `track_dangling` | `drc.json` |
| 7 | Courtyard overlaps C3/U1, TP10/C17 | **Not fixed.** Both remain | `drc.json` |
| 9 | L1 MPN undecided | Done, see section 1 | |
| 11 | No test point names | Done, see section 1 | |

Not re-examined: findings 10 (edge via fence, optional) and 12 (J50 hand-fitted).

## 3. DRC (`drc.json`, all severities, all track errors, schematic parity)

96 violations, 1 unconnected, 0 parity. Breakdown: 81 `lib_footprint_mismatch` (silk removed on parts in 066, benign), 13 `track_not_centered_on_via`, 2 `courtyards_overlap`. No `silk_overlap`, `hole_to_hole`, `track_dangling` or clearance violation. Versus 066 as received: -1 unconnected (zone), -3 dangling, -3 hole-to-hole, +9 not-centred-on-via.

## 4. Remaining work, in priority order

1. Add 1 uF/50 V next to U1 pin 1.
2. Re-centre the `ACT_5V` track ends on their vias (or use two vias at 0.6 mm or more pitch), and the two `SAFE_3V3` ones.
3. Solid GND connection for U30 pin 4 and the buck Cin/Cout GND pads; move C30 closer to U30 pin 3 and pin 4.
4. Confirm the FXL0530 land pattern, then update the footprint.
5. Separate C3/U1 and TP10/C17 courtyards; optionally delete the J50 pin 1 stub.

## 5. Method and limits

TP labels were added headless with KiCad 10 `pcbnew` to a copy of your board (`SaveBoard(..., aSkipSettings=True)`); nothing else on the board was touched (hash of the input kept in /tmp only). Part numbers are from the JLCPCB and LCSC product pages on 2026-10-19; stock changes daily. Top and bottom renders `board-top.png` and `board-bottom-mirrored.png` were inspected at zoom (top half and bottom strip); labels on the track ring and over the pour are legible but sit over copper in places (`STEPPER`, `PERMIT`).

## 6. Hashes (SHA-256)

- `allsky_controller.kicad_pcb` 6ce8ae128b2959ed3b84f10e7e8455361aa36a36f8688b1f452f9fbff8e7c65b
- `allsky_controller.kicad_pro` 262ccad2fe2234fcd54c3fa6417ff94e4e3e33e1b2fa301a6eed400f58d2316b
- `allsky_controller.kicad_sch` de2f4a77d68ef10751ad49f4abf582d2520e4beb1662173ff7ade588989fbc0d
- `drc.json` deb7d53e2b5c5798380d98f2b697d7509bf82710a3d4810977818bf501c4de22
- `bom.csv` 1231fd2714f16a2a043dcefaa3543b24b6b6b9d18d730c07d03aa2b6253fc48f
- 066 board as copied: 0494900e906c6cd022b730143ac65c513a5bc3604e8b5000439099688a2fb664

Opening these files in KiCad rewrites them; open a copy.
