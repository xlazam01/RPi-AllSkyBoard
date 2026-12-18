# Full Controller Schematic (Revision 059) and Stale Unrouted Placement Draft

The full electrical draft includes a raw 12V input, independent SAFE_3V3 fed from raw 12V upstream of a single PERMIT-controlled high-side 12V switch (SWITCHED_12V), watchdog (no arming), ACT_5V buck, heater, fan/tach, servo level shifter and unmodified five-wire stepper (both on ACT_5V), Pi40-pin header and **two independent Pi I2C sensor buses (no multiplexer)** with three provisional sensor ports. **91 components, 51 named nets, 31 intentional NC terminals, 12 schematic pages.** Functional drawing completion is not electrical, mechanical, routing or fabrication approval.

Current schematic package: 059-fan-header-schematic, **schematic-only**. Human-review change 2026-10-07: fan connector J41 is the standard 3-pin PC fan header (Molex KK 254, 22-23-2031) instead of JST PH; nets and pin order are unchanged. Previous: 058-simplified-watchdog. Direction for 058 (2026-10-07): remove the three TPS3808 supervisors (U17/U18/U20), the U11 heartbeat buffer, R13 and D41, and unify passive values. Rail supervision is now one Schmitt input: U19 reads `PI_3V3` directly (VT+ 1.48-1.92V at 3V, so Pi 3.3V *loss* is detected, a 3.07V brownout is not); SAFE_3V3 has no monitor because its loss unpowers the logic and R15 holds PERMIT low. The qualifier delay is R14 (100k) + C27 (100n) into the U21 Schmitt: about 8ms nominal, 5-13ms with tolerances (`watchdog-traces.json`), replacing the 12-28ms TPS3808 release; faults still mask PERMIT immediately through HEALTH_CLR_N at U25. U13 unit 1 now inverts `PI_HEARTBEAT` directly into `HB_FALL_CLK`, and HC123 channel 1 triggers on rising B (A grounded) instead of falling A. Value unification: capacitors 10u/50V (C1, C3, C10, C30), 22u/10V (C32, C33, C52), 1u/50V, 100n/16V (incl. C31); resistors 100R (I2C series R71/72/75/76/79/80 and R54), 1k, 4.7k, 10k, 100k (incl. tach divider R58-R60), 390k 1%; C3 moves to a 1210 footprint; the tach gate tops out near 4V at 12V so the 5.1V zener D41 is deleted. Its `electrical-change.json` lists the exact source delta against 057. Previous: 057-no-arming-schematic (user direction 2026-10-06, two steps): (1) drop reverse-polarity, fuse and TVS protection (keyed J1 only); one PERMIT-controlled 12V switch (Q1 re-oriented, Q2/R1 gate drive) replaces the per-output gating, the TPS22918 motion switches and the motion interlock; the Pi drives heater, fan, servo shifter and ULN2003 directly; `PROTECTED_12V` becomes `SWITCHED_12V`; transistor stages are drawn as wired cells (bias/load resistors connected directly to the device pins). (2) Remove arming: PI_ARM, U12, U22-U24 and their resistor/test point/bypass parts are gone and `PERMIT = HEALTH_CLR_N AND QUAL_OK`. `power-preservation.json` and `watchdog-preservation.json` record the explicit deltas against the locked 006/016 baselines. ERC: 0 errors, 3 explained warnings (KiCad's 74HC123 footprint filter is DIP-only; the SO16 part is intentional), no ignored checks or exclusions. Reviews 041-050 and 052-056 are retained probes or unsealed intermediate builds; 051-permit-switch-schematic is the sealed pre-arming-removal package.

**Current placement package: 060-top-side-placement** (schematic of 059 unchanged plus the unrouted native board; `build_review.py <dir> --with-pcb`). 65x56mm, 3mm corner radius, JLCPCB Economic PCBA (top-side SMT/through-hole; Pi header J50 bottom, hand-fitted), 2-layer 1oz 1.6mm HASL lead-free. Rules and decisions: [placement-brief.md](placement-brief.md). DRC 0 physical violations, 222 unrouted airwire pairs, one explained U10 footprint-filter parity warning, rule negative controls (0.151mm clearance, 3mm copper-edge) reject as expected. Not stack-fit, routing or fabrication approval; gate 2 awaits the user.

**Older placement packages (039 and earlier) are stale**: they predate the 051+ schematic changes and are kept only as history.

Previous schematic package: 040-schematic-library-two-bus (mux removed, two Pi I2C buses, straight connectors, KiCad library symbols, power symbols).

Previous completion package: 039-four-corner-controller-unrouted. Fixed65x56mm, four Pi mounting-hole corners, explicit two-sided functional placement. Electrical definitions and net partitions are unchanged from 031-full-controller-unrouted, which is retained untouched. Its `inputs.json` gives the exact source revision; `validation.json`, `erc.json` and `drc.json` give actual executed results. 027-full-controller-unrouted is retained unchanged, including its original documentation and findings:15 clearance errors,1 J50 library mismatch warning,405 unrouted connections. Reviews028/029 are repair probes, not sealed completion packages. Review030 stopped at the native-save settings rewrite; that was corrected with `SaveBoard(...,aSkipSettings=True)` without relaxing hash checks. Reviews024-026 retain unfinished checks. 016-watchdog-final and 006-power-increment-a-final are not modified by any build. Each has one observed `allsky_controller.kicad_pro` mismatch: review 006 since its seal, review 016 since Oct 3 22:56, after the 039 audit at 22:52, which is consistent with a KiCad GUI open/save. Both are **failed historical seals**, recorded by 040, not repaired or falsely called intact. Review 040 re-baselines 006/016 preservation on connectivity (exact pin nets, values, MPNs, package names); native drawings were intentionally redrawn for library symbols.

User-confirmed installed items: **Waveshare PoE M.2 HAT+ (B), JX PDI-2205MG servo, 5V28BYJ-48**. The PoE link is not a sensor-module answer. Actual SHT30/TSL2591 modules are **UNKNOWN**: their regulator/pullups/current/ESD and physical pin order are unverified. Do not connect unidentified modules using these proposed pin orders.

## Actual Checks and Limits

- Source/XML exact partitions, component fields, native units, manufacturer pin names/package order and independent source/XML/PCB pad maps are checked. The board has158 schematic footprints plus4 board-only holes,525 numbered terminals, **zero tracks, arcs, vias and copper zones**. Fixed outline, all maintained positions/sides, all40 header pad coordinates and both-side2.95mm-radius mounting hardware clearance are independently checked.
- Full-schematic ERC must have **0 errors/0 warnings**, no ignored checks/exclusions; CLI success is not used as the count.
- DRC includes all severities, all track errors and native schematic parity: **0 physical violations,0 parity issues,405 unrouted connections**, no ignored checks/exclusions. The unrouted errors remain enabled and reported: **not a passing final PCB**.
- KiCad10 loads **0.15mm minimum and0.15mm Default netclass clearance**, using the calibrated complete version5 net-settings schema. `clearance-validation.json` records all15 VSSOP gaps as exactly0.15mm and a temporary0.151mm Default-clearance negative control that restores all15 errors. No clearance below0.15mm, footprint change, exclusion or mismatch suppression is used. This is a **proposed manufacturing profile, unapproved**, not bench or manufacturing acceptance.
- J50 is transformed by bundled KiCad10 `pcbnew.Flip`, including all native geometry/layers/pad shapes and angles; the maintained bottom-side top-view90-degree input becomes native-90 degrees. Native DRC confirms the canonical library footprint matches. Exact socket orientation and stack-height fit still require physical confirmation.
- Watchdog: **16 cases,253 vectors,79 assertions,four rejected mutations**, actual XML contracts checked (no arming; startup, rail/timeout faults with stuck heartbeat levels, timeout phase offsets and the qualifier release aperture). Event evaluation is restricted to Watchdog-owned symbols while accepting new consumers.
- Outputs: **256 vectors,2,048 load comparisons,sixteen rejected wiring mutations**, physical switch polarity and default-off paths, PERMIT low leaves heater/fan/buck/servo/stepper dead, SAFE supply upstream of the switch, Pi header off all power rails. Boolean settled-state only; no per-output second shutoff exists.
- Repeat compares native schematic/PCB bytes and local libraries. Relocated audits freshly export XML/ERC/PCB DRC and run all six copied validators, comparing deterministic results. Source/native/PCB edit guards and old-package hash audits are executed.

These are artifact and ideal-logic checks, **not analog simulation, bench evidence, timing/race proof or safety certification**. No SPICE models, Gerbers, drills or manufacturing/assembly outputs. KiCad application resources/fonts and the external pinned Python remain dependencies, not a hermetic build.

## GPIO Proposal

Top-view physical numbering; BCM assignments remain provisional until Pi5 software/PWM ownership acceptance. One controller service owns GPIO/I2C. MQTT commands must not directly generate the heartbeat.

| Function | BCM | Physical J50 pin |
| --- | ---: | ---: |
| SDA / SCL | 2 / 3 | 3 / 5 |
| Heartbeat | 17 | 11 |
| Heater PWM | 18 | 12 |
| Servo PWM | 19 | 35 |
| Fan request | 5 | 29 |
| Coil1 /2 /3 /4 | 16 /20 /21 /26 | 36 /38 /40 /37 |
| Fan tach, inverted | 24 | 18 |
| Top sensor bus SDA / SCL (I2C1) | 2 / 3 | 3 / 5 |
| Bottom sensor bus SDA / SCL (I2C3, `dtoverlay=i2c3-pi5,pins_14_15`) | 14 / 15 | 8 / 10 |

J50 pins1/17=PI_3V3;6/9/14/20/25/30/34/39=GND. **Pi5V pins2/4 and EEPROM pins27/28 intentionally NC**; former DOME_VALID (15), ARM (13), servo/stepper request (31/33), mux reset (16) and other unused GPIOs NC. Using GPIO14/15 for I2C3 removes the UART0 console from the header. ACT_5V/SAFE_3V3 never supply Pi power. Independent heater/servo PWM on Pi5 remains a software gate.

## Connector Proposal

All connectors are straight (vertical / top-entry).

| Reference | Proposed order | Limits |
| --- | --- | --- |
| J1 | 1 raw12V,2 GND | 2.54mm input pads; **keyed/polarized connector required: no polarity protection**; source/harness/connector MPN open |
| J40 | 1 switched12V,2 switched heater return | Straight JST-PH B2B-PH-K; nominal12V/5W heater |
| J41 | 1 GND,2 switched fan12V,3 tach | Standard PC fan header: Molex KK 254 3-pin vertical (22-23-2031, footprint Molex_KK-254_AE-6410-03A); mates stock NF-A6x25 FLX plug |
| J42 | 1 GND,2 ACT_5V,3 signal | 2.54mm3-pin; installed JX harness orientation/stall/voltage open |
| J43 | 1-4 coil1-4 (usual blue/pink/yellow/orange),5 ACT_5V common (red) | Straight JST-XH B5B-XH-A, 2.50mm, mates the stock 28BYJ-48 plug; actual plug order/coil sequence unverified; no bipolar modification |
| J60 / J62 | 1 GND,2 PI3V3,3 SDA,4 SCL | Top bus: dome SHT30 / TSL2591; straight JST-PH B4B; **provisional, not verified module pinout** |
| J61 | 1 GND,2 PI3V3,3 SDA,4 SCL | Bottom bus: external-air SHT30; straight JST-PH B4B; **provisional** |
| J50 | Female40-pin socket below board | Exact extension, stacking height/MPN and bottom-view orientation open |

No I2C multiplexer: the two same-address SHT30s sit on different Pi buses. Top bus (Pi I2C1, GPIO2/3) carries J60 dome SHT30 and J62 TSL2591 and relies on the Pi's 1.8k pullups; no board pullups. Bottom bus (Pi5 I2C3, GPIO14/15) carries J61 and has candidate 4.7k pullups R77/R78 because these GPIOs have no Pi pullups. Every port has 100R series damping (R71/R72, R75/R76, R79/R80) and a 100n bypass (C61-C63). Sensor ports, bypass and pullups use **PI_3V3 only; no sensor load on SAFE**. 15cm cables/100kHz starting rate and total pullups with actual modules require rise-time checks.

## Candidate Parts

`bom.csv` lists every component, MPN/status, constraint, footprint and datasheet. All JLCPCB C IDs and exact passive/connector/inductor MPN choices are unapproved; no stock or assembly availability claim.

| Instances | Candidate | Important limits |
| --- | --- | --- |
| Q1/Q2/R1/R2/D1 | AO4407A;AO3400A;1k;100k;BZT52C10-7-F | Single high-side PERMIT switch: Q1 S=raw input, D=load (body diode blocks input to load when off); Q2 pulls the gate low through R1; gate slew/inrush and partial-power default-off open |
| Q41 | AO4407A | Fan switch, normal high-side orientation S=input/D=load; sustained fan OVP open |
| D40 | BZT52C10-7-F | Gate clamp (same part as D1); low-current clamp qualification open |
| U1 | TPS70933DBVR | Independent SAFE fed from raw12V;IN1/GND2/EN3NC/NC4NC/OUT5; abs max 30V; Ceff, hot load/Iq open |
| U10 | 74HC123PW,118 (TSSOP-16) | Explicit2 timing channels+power;390k/10uF nominal1.95s, not guaranteed timeout |
| U19/U21;U13 | SN74LVC1G17DBVR;SN74LVC2G14DBVR | U19 Schmitt on PI_3V3 (presence only); U21 Schmitt on the R14/C27 qualifier delay; U13 unit 1 heartbeat inversion (unit 2 unused: input grounded, output open); Ioff testpoints do not prove arbitrary ramps |
| U14 | SN74LVC1G74DCUR | Heartbeat-edge capture; async clear aperture/minimum fault pulse/metastability unproven |
| U15/U16/U25 | SN74LVC1G08DBVR | Combinational fault masking; U25 generates PERMIT |
| R14/C27 | 100k;100n/16V | Qualifier release delay about 8ms nominal (5-13ms with R14 +/-5%, C27 +/-20%); falling delay not relied on |
| U30/L1/C30-C33 | AP63205WU-7/4.7uH candidate | Fixed5V/nominal2A buck on SWITCHED_12V; Ceff, Isat/DCR, hot power/converter placement open |
| Q40/Q42/Q43 | AO3400A | G1/S2/D3;48mohm max at2.5V,VGS abs+/-12V,VDS30V;Q42/Q43 replace unsupported3.3V 2N7002 candidates |
| U52 | SN74AHCT1G125DBVR | One-way buffer, VCC ACT_5V (dies with PERMIT), OE tied low, 3.3V TTL input; no SAFE_3V3 load; intermediate ramps unproven |
| U53 | ULN2003APWR (TSSOP-16) | Unipolar sink;COM on ACT_5V (internal clamp diodes);3.3V Pi drive/coil current/aggregate heat open |

Symbols are exact KiCad 10 library symbols. Where KiCad has no symbol for the fitted MPN, a pin-identical library sibling carries the real MPN in Value/BOM: AO4407A->`Transistor_FET:IRF7404`, TPS70933->`Regulator_Linear:TLV70033_SOT23-5`, SN74LVC1G74->`74xGxx:74AUP1G74`. Each component's `symbol_basis` records which applies; validators check manufacturer physical pin roles against the library pins.

## Power and Gating

SAFE screen: **9.667404mA mixed static/testpoint terms;14.582327mA with typical/assumed dynamic additions** was the 040 figure; 051 removes the gating ICs, output pulldowns, ULN input allowance and load-switch inputs: see `supply-budget.json` (**static 0.660mA, 4.020mA with typical/assumed dynamic additions** after supervisor removal; 0.812/4.172mA before it; one added SAFE logic IC: the servo translator). It separates specified testpoints from assumed loads; **guaranteed total maximum is unknown**. The20mA number is an unapproved screening ceiling, not a proven limit. Sensor SAFE load is0 by topology. Input corners,Iq,copper/airflow and60C hot soak remain open.

Heater nominal current at12V is5/12=0.4167A. Servo stall, stepper winding/current, fan maximum, minimum buck efficiency and available PoE12V power after Pi/SSD loads are unknown. Budget expression: `5W/12V + fan_A + 5V*max(servo_A,stepper_A)/(12V*efficiency) + SAFE/support loads`, **not verified capacity**; servo and stepper are now powered together whenever PERMIT is high. Nominal2A ratings do not close it; no heater shedding fitted.

PERMIT requires a present Pi 3.3V rail (U19 Schmitt), an unexpired heartbeat timer and a genuine falling heartbeat edge captured since the last fault, then the RC-delayed qualifier. SAFE loss is not monitored: it unpowers all gates and R15 holds PERMIT low. **There is no arming:** after any fault PERMIT returns automatically once genuine heartbeat edges and the qualifier delay complete, so a recovering Pi regains power without a deliberate software step; all actuator inputs default low through pulldowns. No AND-gated clocks; ideal faults directly mask permission and clear storage; a stuck heartbeat level cannot restore permission. **Clock/clear recovery/removal, near-timeout minimum clear pulse,MR acceptance and partial-power behavior remain critical unproven gates.**

**PERMIT now acts on one switch.** PERMIT high turns Q2 on, which pulls Q1's gate below its source through R1 and closes SWITCHED_12V; R2 holds Q1 off otherwise and R15 holds PERMIT low while the logic is unpowered. SWITCHED_12V feeds the heater (Q40 low-side), fan (Q41 high-side), tach bias and the ACT_5V buck (servo and stepper). SAFE_3V3, the watchdog and the Pi sensor rail do not depend on the switch. Heater, fan, servo shifter and ULN2003 inputs are driven directly from Pi requests with local pulldowns; there is no per-output second shutoff, no DOME_VALID gate and no motion interlock, so a stuck-on Q1 leaves every load powered and servo/stepper exclusion is software only. Shorted heater FET can leave heat ON until PERMIT drops; no thermal cutoff fitted. Tach biases from the switched fan rail and pulls up only to PI3V3 through an insulated-gate transistor; actual leakage/threshold/ramp-backfeed requires bench tests. No SAFE pullup to GPIO.

**No input protection:** the fuse, SMBJ TVS and reverse-polarity P-FET are removed; J1 must be a keyed connector and the source must limit fault current. Source voltage/fault behavior,input transients,short-circuit behavior behind Q1,Q1 gate slew/inrush,sustained fan OVP,TPS709 low-output reverse-current caveat,buck reverse energy,Ceff/passive ratings and harnesses remain unresolved. See evidence.md.

## Mechanical and Approval Gates

**Fixed65x56mm four-corner proposal.** User direction on2026-10-03: "use the four hole on the RPI as corners for the pcb". This supersedes the two-hole65x128mm growing strip; it does not approve stack fit or fabrication. See mechanical-direction.md. Official Pi5 drawing gives58x49mm mounting spacing. Controller holes are2.7mm NPTH/M2.5 at(3.5,3.5),(61.5,3.5),(3.5,52.5),(61.5,52.5), each3.5mm from the outline. Pi's full85x56mm board is not copied. Drawing dimensions are approximate and explicitly not production data.

J50 is a bottom female socket with pin1 at(8.37,4.77), pin2 at(8.37,2.23), rows centred at y=3.5mm and2.54mm pitch. Native flip/rotation and all40 positions are checked. The previous y=6.04mm origin was corrected. Exact extension/socket MPN, stack height and physical orientation remain acceptance gates.

Top carries the raw input/SAFE supply, the PERMIT switch, the buck input/bootstrap/inductor/output bank, drivers and all external connectors (all stale 039 placement, pre-dating the 051 change). In the stale 039 placement, sensor JST-PH right-angle ports face east; heater/fan/stepper face south; servo retains standard3-pin header. Bottom carries watchdog/PERMIT-qualifier SMD logic and nearby bypass/default passives, plus C62 at its port. **Provisional bottom body-plus-solder envelope <=2mm**, excluding the socket; exact passive heights, especially C10, must meet it. Measured installed gap must exceed this plus assembly/deflection clearance. No tall inductor or external port below the board. Installed PoE M.2 HAT+ (B),SSD/transformer/heatsink/12V-access/wire-bend and enclosure clearances remain unknown.

Placement views use real native footprints. The combined rawSVG is retained with real DRC pad-to-pad airwire overlay, **not routes**. Separate top/bottom views omit F.Fab value clutter and use compact review labels; bottom uses top-view coordinates, viewed through the board. No collision, hole/edge finding or silkscreen rule is hidden or disabled. Explicit functional placement is not final pin-level low-inductance/return-path, thermal or routing approval. Image inspection does not approve stack fit or manufacture.

**Gate 1 (schematic complete): approved by the user on 2026-10-07** for 059-fan-header-schematic (schematic only; open hardware checks in this README stay open). Gate 2 (placement) not yet requested. The placement brief is [placement-brief.md](placement-brief.md); placement.json holds the matching top-side 65x56mm proposal (91 parts, J50 on bottom), built and sealed as 060-top-side-placement.

**User approval of the full schematic and placement is required before routing.** No automatic routing next step,fabrication approval,Git initialization or commits.

## Rebuild and Audit

Electrical authority: circuit.py. Separate presentation/placement: presentation.json,completion-presentation.json,placement.json. Local libraries under `libraries/` are a hash-checked subset of KiCad 10 (symbols plus `footprints/<Library>.pretty`), derived from the circuit by `generate.py`; edited or stale copies are refused, and `generate.py --refresh-libraries` rebuilds them after review. build_review.py snapshots every maintained Python/JSON/document/evidence/library input and runs the schematic validators. Packages contain local library tables/licenses,BOM,source/XML,settings,primary hashes,PDF/SVG/PNG,toolchain/commands,repeat/edit guards,preservation/relocated audits and exact manifests. Optional3D models are omitted,not substituted.

Use the existing Python3.11.11 and a **new unused** output directory. The default build is schematic-only; `--with-pcb` is reserved for the migrated placement path:

```sh
.scratch/kicad-design-workflow/prototype/.venv/bin/python design/allsky-controller/build_review.py design/allsky-controller/reviews/059-...
.scratch/kicad-design-workflow/prototype/.venv/bin/python design/allsky-controller/verify.py design/allsky-controller/reviews/059-fan-header-schematic --manifest
```


Revision is SHA256 of the sorted input-hash map,not Git. Existing outputs/native edits are refused. Reproduce old revisions using their complete source snapshots,not today's helpers against old sealed bytes. Native project viewing is available; approval still requires all sheets,pin mappings,placement and open gates.

## Historical Documentation

The earlier power/watchdog-only descriptions are preserved in review016's README snapshot and review027's README snapshot. Their component/net counts and acceptance status describe those revisions only. Review006's observed historical seal mismatch remains reported; no old file is repaired or resealed.