# Layout review: 068-u1-input-cap

Date 2026-10-19. Input: the board of 067-review-fixes as you left it (SHA-256 c440dad4...c92b8, includes your C30/U30 move). Change in this version: a local input capacitor for U1.

## 1. Change

| Item | Result |
| --- | --- |
| Schematic (`power.kicad_sch`) | New **C5**, 1u/50V X7R, `C_0603_1608Metric`, on `RAW_12V` at U1 pin 1 (IN) and GND, next to C4. Wires and junction added; the rest of the sheet is unchanged. Net check from a fresh netlist export: `RAW_12V` = C4.1, C5.1, D1.1, J1.1, Q1.1-3, R2.1, U1.1. ERC: 0 errors, same 3 `footprint_link_issues` warnings as before. |
| BOM (`bom.csv`) | C5 row added (MPN still TBD, same 1u/50V class as C4). L1 row carries over the FXL0530-4R7-M / C177246 choice from 067. |
| PCB | C5 on F.Cu at (162.9, 87.0), rotated 90, pad 1 (`RAW_12V`) at (162.9, 87.775) joined to the existing 0.3 mm `RAW_12V` track at y 88.33 by a 0.3 mm stub; pad 2 (`GND`) at (162.9, 86.225) sits in the F.Cu GND pour, 0.78 mm from a GND via. Pad-to-pad distance to U1 pin 1 is 3.8 mm (was 49.2 mm). |

Why not closer: a first position directly below U1 hit `PI_COIL_3` and `PI_COIL_4` tracks and vias. A search over the F.Cu copper found 546 legal positions touching `RAW_12V` copper; this is the closest (3.2 mm to the pad, 0.65 mm moved east to clear U1's courtyard). C5 is a clone of C4's footprint, so it adds one more `lib_footprint_mismatch` warning.

## 2. Checks

| Check | Result |
| --- | --- |
| DRC, all severities, all track errors, **schematic parity on** (`drc.json`) | 97 violations, 1 parity warning, 1 unconnected, none new from C5: 82 `lib_footprint_mismatch` (benign, silk removed in 066 plus the C5 clone), 13 `track_not_centered_on_via`, 2 `courtyards_overlap` (accepted by you), 1 `footprint_filters_mismatch` (U10, known and explained), 1 unconnected (J50 pin 1 3V3 stub, waived). No clearance, short, hole or silk finding. C5 is present in the netlist parity with no missing or extra footprint. |
| Your C30/U30 change | C30 pad 3 is now 1.9 mm from U30 VIN (was 3.4). U30 GND pad 4 has a GND via 1.18 mm away and C30 pad 2 has one 1.11 mm away. The pours still connect through thermal reliefs (no per-pad override); you chose via connection, which is what the data shows. Not simulated. |
| Visual | Schematic power sheet rendered and checked: C5 sits on the 12 V rail beside C4. The C5 and C4 value texts are close together but readable. PCB renders `board-top.png`, `board-bottom-mirrored.png` regenerated; I did not zoom-inspect the C5 area of the board image. |

## 2b. Orderable BOM (added after the first 068 build)

Goal: open the JLCPCB assembly order, upload `bom-jlcpcb.csv`, and get every part code and price without searching.

| Item | Result |
| --- | --- |
| Files | `bom-jlcpcb.csv` (Comment, Designator, Footprint, LCSC Part #; 23 lines, 75 parts, connectors and test points left out), `jlcpcb-availability.csv` (library type, stock, unit price, checked 2026-10-19), `bom.csv` (full list, now without test points). |
| Part codes | All 75 non-connector parts carry an MPN and an LCSC code, in the schematic as hidden `MPN` and `LCSC` fields, in the board footprints as the same fields, and in the BOM. No `TBD` remains in any value, MPN or code field of those parts; connectors still show `TBD` MPN/code (ignored as requested). |
| Values cleaned | R1 `1k TBD` -> `1k`, R2 `100k TBD` -> `100k`, L1 `4.7uH / Isat>=3.5A TBD` -> `4.7uH`; the note on the buck sheet no longer says TBD. Capacitor values now state the dielectric of the chosen Basic part: `1u/50V X5R`, `10u/50V X5R`, `22u/10V X5R` (were `X7R`); `100n/16V X7R` is unchanged. Derating at 60 C ambient is acceptable for X5R (rated 85 C), but check the 5 V rail capacitance under DC bias. |
| Test points | TP1, TP2, TP3, TP10, TP12, TP13, TP30 are excluded from the BOM in the schematic (`in_bom no`) and on the board (exclude-from-BOM attribute). |
| Library type | 9 of 23 lines are JLCPCB **Basic**: all resistors except R10, 100n/1u/10u capacitors and AO3400A. 14 lines are **Extended** (no Basic equivalent in these packages): AO4407A, BZT52C10-7-F, TPS70933DBVR, 74HC123PW,118, SN74LVC1G17DBVR, SN74LVC2G14DBVR, SN74LVC1G74DCUR, SN74LVC1G08DBVR, AP63205WU-7, SN74AHCT1G125DBVR, ULN2003APWR, FXL0530-4R7-M, 22u/10V (C29277) and 390k 1% (C163467). Each Extended line adds a JLCPCB loading fee. |
| Stock | Every code is in stock; the lowest are SN74LVC1G74DCUR (4,628), ULN2003APWR (5,372), 74HC123PW,118 (6,707) and AO4407A (13,995), all far above the quantity needed. Estimated parts cost at quantity 1 is about 4.78 USD per board before fees. |
| Economic assembly | The pages for C426698, C5375976, C29277, C7666, C7836, C70285, C177246 and the resistors C11702, C25076, C25741, C25744, C25900 show "Economic and Standard". The other codes (C1525, C15849, C440198, C20917, C16072, C155227, C89347, C2071056, C7484, C126289, C163467) are in stock in the library but I did not read their assembly type individually. |

Changes versus the earlier choices, for your decision: **U13** moved from TI SN74LVC2G14DBVR (C12401, stock 4) to the UMW part of the same name (C5375976, stock 55,888); it is a second-source clone with the same pinout. **R10** keeps 390k 1% because it sets the watchdog timeout; no Basic 390k exists, and a Basic 330k would shorten the timeout by about 15 percent (not done). **1u, 10u, 22u** capacitors changed from X7R to the X5R parts that are Basic or in stock. Not done: pick-and-place (CPL) file and rotation corrections for JLCPCB.

Other things in this board state that are not from this step: the DRC now lists a courtyard overlap TP30/L1, two `silk_overlap` and two `silk_over_copper` findings on the `12V` and `5V` labels near J1 and TP30. These come from your latest moves of L1, TP30 and the labels; I did not change them.

## 3. Still open from 067

1. 13 `track_not_centered_on_via` findings (11 `ACT_5V` at the via cluster near 153.7, 123.3 and 153.0, 124.1; 2 `SAFE_3V3` at 143.5, 84.4).
2. FXL0530 land pattern is not yet confirmed against the datasheet (board still has the Bourns SRP5030T footprint).
3. Optional: delete the J50 pin 1 stub so DRC is clean.

## 4. Method and limits

Schematic edited directly in the native file (one new symbol, two wires, one junction, deterministic UUIDs); the generator `circuit.py` was not updated, so a regeneration from it would drop C5 until it is added there. Board edited headless with KiCad 10 `pcbnew` (`SaveBoard(..., aSkipSettings=True)`). `erc.json`, `schematic.xml`, `schematic.pdf` and `svg/` were regenerated from the edited schematic.

## 5. Hashes (SHA-256)

Final state after the BOM step (hashes in section 1 and 2 of this review describe the earlier build):

- `allsky_controller.kicad_pcb` c89542428fc61a980575a42fc80ba35dd1e7d3eb2f570a5d658989dcbd3cbbb5
- `allsky_controller.kicad_sch` de2f4a77d68ef10751ad49f4abf582d2520e4beb1662173ff7ade588989fbc0d
- `power.kicad_sch` f4da856d31381a83d7a2e59d77be2809fa9b4fef421df8a2a593f1e7ead45305
- `drc.json` 9c36548efe3a23022858145629367e4c00ae54859339f949e1059f53cdb25b79
- `erc.json` ff62be3c510123565a455c8eb900c661b81eff9ac4a2f19aeeb2236a28c02b64
- `bom.csv` 57fa148805acec98cdad047809d34914ede2b3a295f6d81c3bc7ad8ebeab5e7d
- `bom-jlcpcb.csv` ce7ddab04afda066a8f329d1efb5729b41b29a9d248f9eb1983c1427e6801fef
- `jlcpcb-availability.csv` 9a852f27eb78b844f62e5b01b9b40d6ab29f8581c92bd5834c16268161f54212

Opening these files in KiCad rewrites them; open a copy.
