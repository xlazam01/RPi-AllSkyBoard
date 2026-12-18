# Placement Brief (DRAFT, not approved)

Source schematic: reviews/059-fan-header-schematic (current schematic package). Gate 1 human review complete; approval row still to be recorded in the design contract. Approval of this brief is a prerequisite to any placement.

## Board

| Item | Decision |
| --- | --- |
| Fabricator | JLCPCB, standard process (not high-definition), design rules at published manufacturer minimums |
| Stackup | 2 layers, 1 oz finished outer copper, 1.6 mm, FR-4 |
| Finish | HASL lead-free |
| Assembly | JLCPCB Economic PCBA: single-sided placement (SMT and through-hole from the top side only), 2-50 boards, mouse-bite panel, standard stackup, no edge rails or fiducials needed, 255 C reflow |
| Population | SMT and edge connectors on top side. Exception: Pi header J50 on bottom side, hand-fitted by the user (not assemblable by JLCPCB Economic PCBA) |
| Assembly limits | Smallest package 0402, smallest IC pin pitch 0.4 mm, board thickness 0.8-1.6 mm; no 0201 parts in the current design |
| Outline | 65 x 56 mm, 3 mm corner radius |
| Mounting | Four 2.7 mm NPTH at (3.5,3.5), (61.5,3.5), (3.5,52.5), (61.5,52.5), isolated from GND, 2.95 mm radius hardware keepout on both sides |
| Height | No constraint besides Pi stack gap and M.2 HAT+ clearance (see mechanical-direction.md) |
| Ambient | Max 60 C, no condensation |

## Fixed connector positions

| Edge | Connectors |
| --- | --- |
| Top | J50 Pi header (bottom side) |
| Left | J43 stepper (XH 5-pin), J60 dome SHT30, J62 TSL2591 |
| Right | J61 air SHT30, J41 fans, J42 servo |
| Bottom | J1 12 V input, J40 heater |

Fallback: if J43 does not fit on the left edge, move it to the bottom edge. Decide at placement, record in the review.

## Electrical constraints

- 12 V input max 2 A; fan 0.3 A; heater 5 W (about 0.42 A at 12 V). Power-path traces sized for 2 A with limited temperature rise at 60 C ambient (IPC-2221 external layer), or poured.
- 2-layer board: no ground plane. Use a deliberate GND pour on the bottom layer, keep it unbroken under timing and watchdog circuits, and keep buck input capacitor, switch, inductor, diode and output capacitor loop compact.
- Netclasses: Default, Power (12 V path, heater, fans), Sensitive (watchdog RC timing, feedback). Values TBD below.

## DRC rules (JLCPCB rigid PCB capabilities, 2-layer 1 oz, captured 2026-10-07)

Rules are set at the manufacturer minimums as decided. Source: user-supplied PDF of jlcpcb.com/capabilities/pcb-capabilities.

| Rule | Minimum used | Note |
| --- | --- | --- |
| Track width / spacing | 0.15 / 0.15 mm | Chosen above the 0.10 mm manufacturer minimum. Track width tolerance +/-20%. Power nets use wider tracks by current, not by rule |
| Pad to track | 0.15 mm | Chosen above the 0.10 mm manufacturer minimum |
| SMD pad to pad, different nets | 0.15 mm | Matches the proven VSSOP pad gap. Minimum SMD pad 0.25 x 0.25 mm |
| Same-net track spacing | 0.25 mm | Manufacturer limit, not enforceable by a KiCad clearance rule; check in review |
| Via drill / diameter | 0.15 / 0.25 mm absolute; preferred drill 0.20 mm | Diameter at least drill + 0.1 mm (0.15 preferred). Drill 0.15 or 0.20 mm with diameter under 0.45 mm costs extra |
| PTH annular ring | 0.18 mm absolute, 0.25 mm recommended | Through-hole connector pads |
| PTH hole size | at least 0.5 mm recommended | Tolerance +0.13 / -0.08 mm |
| NPTH hole | at least 0.5 mm | Mounting holes 2.7 mm. Draw in mechanical or keep-out layer |
| NPTH pad annular ring | 0.45 mm if a copper pad is used | Mounting holes have no pad |
| Via hole to track | 0.20 mm | |
| PTH to track | 0.28 mm, 0.35 mm recommended | |
| NPTH to track | 0.20 mm | |
| Hole to hole, via | 0.20 mm | |
| Hole to hole, pad | 0.45 mm | |
| Copper to routed board edge | 0.20 mm | Outline tolerance +/-0.2 mm regular, +/-0.1 mm precision |
| Soldermask expansion | 1:1 | Keep 0.09 mm between mask opening and neighbouring traces |
| Soldermask bridge | 0.10 mm (green, red, yellow, blue, purple); 0.13 mm (black, white) | Use a non-black, non-white colour |
| Silkscreen line width | 0.15 mm | |
| Silkscreen text height | 1.0 mm (40 mil) | Width to height about 1:6 preferred |
| Pad to silkscreen | 0.15 mm | |
| Rectangular holes and slots | Not supported without rounded corners | Draw slots with rounded ends |
| Thickness | 1.6 mm, +/-10% | |

Notes:
- Vias at 0.15/0.25 mm or 0.20 mm drill with small diameter cost extra. Use a 0.3 mm drill / 0.6 mm diameter via by default; the minimum stays the rule limit.
- With 1 oz copper and a 2 A input, track width of about 1 mm or a pour; confirm against IPC-2221 in the netclass table.

## Placement order

Fixed anchors, 12 V entry and power path, buck converter, decoupling at IC pins, functional clusters (watchdog, permit logic, supervision, heater/fan drivers, sensor interfaces), connector-side protection and series parts, remaining passives. Test points at accessible edges.

## Open items

- Connector MPNs and mating cable directions.
- Top-side fit: courtyard area about 1330 mm2 of about 3500 mm2 usable (38%), routability unproven.
- Pi header stack gap and M.2 HAT+ clearance.
- Approval of this brief, with date.
