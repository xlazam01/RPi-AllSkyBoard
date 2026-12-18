# Layout review: 066-human-routed-stitching

Date 2026-10-19. Reviewed object: the human-routed board from 065-refined-r2, after the changes listed below. Schematic (revision 059 plus the 060-065 footprint changes) is unchanged; ERC evidence in `erc.json` is carried over, not re-run.

Not a generator-sealed package: the routing is human work in KiCad, so the old generation manifests were removed from this copy. Identity of this package is given by the hashes at the end.

## 1. Changes made in this step

| Item | Result |
| --- | --- |
| Airflow cutout | Grown from 34.5 x 16.25 mm (559.5 mm2) to 1176.5 mm2 (+110 %). Shape is a rectangle 127.15..171.67 x 91.93..119.01 mm with chamfers TL 6.99, TR 1.89, BR 2.82 mm and R2 on every corner (router-safe). Found by hill-climbing on a 0.05 mm raster; four seeds converged to 1170..1177 mm2. |
| Distance to tracks | Rule used: non-GND copper (track, pad, via) at least 1.5 mm from the cutout edge, GND copper at least 0.6 mm, courtyards 0.5 mm, board edge 2 mm, mounting holes 3.5 mm. Achieved minimum: 1.48 mm to a `RAW_12V` track (rounding of the raster; the 1.5 mm design value minus 0.02 mm). No track, via or pad was moved. |
| GND stitching vias | 70 vias, 0.6 / 0.3 mm, net GND, centre line 0.80 mm from the cutout edge, pitch 1.93..2.01 mm (median 2.00). Gap from each via to the nearest non-GND copper at least 0.38 mm (min 0.15 mm rule). Positions that would have hit copper are shifted along the ring; none skipped. |
| Zones | GND zone refilled on both layers. The F.Cu band between the cutout and the track ring (215 mm2) now carries 79 GND vias and is tied to the B.Cu plane. Before, that region was an empty, unfilled pocket. |
| Silk, top | Connector names: `12V`, `HEATER`, `FAN`, `SERVO`, `STEPPER`, `DOME`, `AIR`, `LUX`, `RPI5 GPIO`. Board name `ALLSKY CONTROLLER` and `MARTIN LAZA` under the Pi header. |
| Silk, bottom | Pin labels at every pad of J1, J40, J41, J42, J43, J60, J61, J62 (`+12V`, `GND`, `RET`, `TACH`, `+5V`, `SIG`, `C1..C4`, `3V3`, `SDA`, `SCL`), full connector names, `ALLSKY CONTROLLER`, `REV A 2026-10`, `MARTIN LAZA`, and the logo. |
| Logo | "Sleeping moon in a nightcap, WATCHDOG, I NEVER SLEEP, with a bone": the moon sleeps, the watchdog IC does not. 22 x 6 mm at the bottom edge, x 137.9..159.9, y 124.8..130.8 mm. Line width 0.15..0.2 mm, text height at least 1.0 mm. Bottom text is mirrored so it reads correctly looking at the bottom. |
| Part silk removed | All silkscreen (outlines, pin-1 ticks) of the non-connector footprints (resistors, capacitors, ICs, transistors, diodes, test points) was deleted, because it was clipped by pads and overlapped between neighbours. Connector footprints keep their outlines. Reference designators were already hidden. |

Why pin labels are on the bottom: the top has no free silk space next to the pads (connector bodies on one side, the track ring on the other). The bottom is empty copper pour, and all connectors are through-hole, so pins are visible there. When the board is stacked on the Pi the bottom faces the Pi, so the logo and pin labels are hidden then; names on top identify each connector.

## 2. Checks run

| Check | Result |
| --- | --- |
| DRC, all severities, all track errors, schematic parity (`drc.json`) | 93 violations, 2 unconnected, 0 parity. Against 065 the 16 `silk_overlap` findings are gone; 81 new `lib_footprint_mismatch` warnings appear because the footprints no longer match the library (silk removed on purpose). The other 12 findings are unchanged; the cutout and vias added none. |
| Silk iteration | Two intermediate runs showed new `silk_overlap` / `silk_edge_clearance` findings (`FAN`, `LUX`, title text); the labels were moved until the finding list matched 065 exactly. |
| Objects preserved | 94 footprints, 734 track segments, 194 original vias unchanged; only added: 70 vias, 8 outline pieces replaced, silk text and logo shapes. |
| Visual | `board-top.png`, `board-bottom-mirrored.png`, `bottom-logo-detail.png` inspected at zoom (top-left, top-right, bottom strips, logo). Residual: a few labels sit over copper pour and over the track ring or tented vias; legible, but not as clean as a hand-placed label. |

Not done: no 3D or stack-fit check, no fabrication outputs, no negative controls for the cutout clearance (the 1.48 mm margin is from the raster plan, not an enforced DRC rule). Silk position was not checked against JLCPCB silk-to-pad cleaning beyond KiCad's DRC.

## 3. Review as a layout engineer

Verdict: routing is complete and DRC-clean except for the items below; it is a good 2-layer result. Not ready for fabrication until the Major items are resolved or accepted.

### Major

1. **U1 (TPS70933, 12 V in) has no local input capacitor.** Nearest `RAW_12V` capacitor is C4 (1 uF) at J1, 49 mm away on a 0.3 mm trace. A 12 V LDO with a long, inductive feed can ring and may be unstable. Add 1 uF/50 V next to U1 pin 1 (C3 10 uF is on the output).
2. **Open connectivity items.** (a) DRC: J50 pin 1 (`PI_3V3`) has no copper to the rest of the net (airwire to the track at 130.6, 85.0). Fine if pin 17 carries 3V3 and you accept the open item; otherwise connect it. (b) DRC: GND zone-to-zone missing connection. Likely the 1.4 mm2 F.Cu island at 123.0..124.7, 91.4..92.6 mm with no GND via inside; confirm in KiCad and add a via or remove the island. Both existed in 065.
3. **Buck stage (U30 AP63205, SOT-26, no thermal pad).** `BUCK_SW` is 5.6 mm at 0.2 mm width; widen to at least 0.5 mm and keep it short. The GND zone connects with thermal reliefs (spoke 0.5, gap 0.5) on all SMD pads: set U30 pin 4 and the Cin/Cout GND pads to solid connection with a via next to each. Cin C30 is 3.4 mm from VIN and about 5 mm from the GND pin, a loop of roughly 15 mm2; move C30 closer. Thermal margin at 60 C ambient is not shown by any evidence in the package.
4. **ACT_5V via cluster.** Four vias at 153.1..153.6 / 123.4..123.9 mm give 3 `hole_to_hole` errors (0.18 to 0.19 mm against 0.1995 mm) and 4 `track_not_centered_on_via` findings. Replace with two vias at 0.6 mm or more centre pitch, centred on the track end.

### Minor

5. U52 (74AHCT1G125) supply pin 5 has its 100 nF (C56) 15.6 mm away at J42; place 100 nF at the pin.
6. Three dangling stubs: `PI_TACH` 0.02 mm at 174.3, 77.7; `PI_SCL_BOT` 0.72 mm B.Cu at 174.6, 77.6; `PI_SDA` 0.2 mm F.Cu at 122.8, 87.0. Delete.
7. Courtyard overlaps: C3 / U1, TP10 / C17.
8. Part silk outlines were removed in this version, so the former 16 `silk_overlap` findings no longer exist. Expect the 81 `lib_footprint_mismatch` warnings; they can be silenced in KiCad's DRC severities if wanted.
9. L1 is still `4.7 uH / Isat>=3.5A TBD`; the SRP5030 and FXL0530 land patterns differ, so pick the MPN before final placement.
10. No GND via fence along the board edge. Optional for this low-speed design; useful if 12 V buck emissions matter.
11. Test points TP1, TP2, TP3, TP10, TP12, TP13, TP30 have no silk names.
12. J50 on B.Cu is hand-fitted (not JLCPCB Economic assembly), as already recorded in the brief.

### Good

- Solid B.Cu GND plane (1914 mm2 main fill) with 212 GND vias; signals on B.Cu cut it only locally. Return paths for the low-speed signals are short.
- Current-carrying widths match the load: `RAW_12V` 2.0 mm main path, `SWITCHED_12V` 2.0 / 1.0 mm, `ACT_5V` 1.0 mm to the servo (J42) via B.Cu, heater and fan 0.6 mm, stepper coils 0.3 mm. The 0.15 mm `ACT_5V` run only feeds U52 and C56, not the servo.
- 0.15 mm tracks are 68 % of segments (499 of 734): within the chosen JLCPCB rule (0.15 mm), no impedance-controlled nets, longest runs (PI_COIL_x about 90 mm) are low speed.
- Decoupling is within 1.2..2.5 mm for all logic ICs on `SAFE_3V3` except U21 (4.1 mm) and U19 pin 2 (4.6 mm); both acceptable.
- Cutout webs remain at least 9.7 mm (right), 10.7 mm (left), 12.7 mm (bottom), 16.2 mm (top, header side). Stiffness against Pi-header insertion force is not analysed.

### Mechanical

Pi 5 SoC, cooler and PoE HAT outlines were not checked against the new cutout; larger removal of board only adds clearance, but stack fit remains unresolved in the brief.

## 4. Reproduction

Native board edited headless with KiCad 10 `pcbnew` (outline, vias, silk, zone refill, `SaveBoard(..., aSkipSettings=True)` so the project file is untouched). The planning scripts are scratch files, not part of the repository; the plan can be rerun from `allsky_controller.kicad_pcb` of 065. DRC: `kicad-cli pcb drc --format json --severity-all --all-track-errors`.

## 5. Hashes (SHA-256)

- `allsky_controller.kicad_pcb` ef1a8a8c40b7fc5046e2c1e7642594214b65a6340e60f96f14771f4990c95351
- `allsky_controller.kicad_pro` 262ccad2fe2234fcd54c3fa6417ff94e4e3e33e1b2fa301a6eed400f58d2316b
- `allsky_controller.kicad_sch` de2f4a77d68ef10751ad49f4abf582d2520e4beb1662173ff7ade588989fbc0d
- `drc.json` f56735ef1c8e97a88565e8133ecc796bc7576b2d4a2798840930e339abc37dd7
- 065 input board 9f1177a86b00ebeefd437e6fd457ad13da7b684a7cc4de21253e9a0eda48a9d8

Opening these files in KiCad rewrites them; open a copy.
