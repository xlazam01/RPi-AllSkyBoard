# Primary Evidence: Full Controller Draft

Retrieved 2026-10-03 directly from manufacturer URLs. PDFs are preserved in `evidence/` and every exact byte hash is recorded by `inputs.json` in each new review package. Manufacturer dates are document revision dates, not retrieval dates.

| Candidate | Primary URL | Retrieved sections and verified facts |
| --- | --- | --- |
| AOS AO4407A | https://www.aosmd.com/sites/default/files/res/datasheets/AO4407A.pdf | Rev11.1 March2024 p1 top-view SOIC pin-1 dot/standard numbering: S1-3/G4/D5-8, diode D anode/S cathode; VDS -30V/VGS +/-25V; p2 RDS(on) 13mohm max at -10V, 17mohm at -6V; p5 SOIC outline. First-page image inspected. |
| TI TPS70933DBVR | https://www.ti.com/lit/ds/symlink/tps709.pdf | SBVS186H July2021 Fig5-1/Table5-1 TPS709 DBV (not TPS709A/B): IN1/GND2/EN3/NC4/OUT5. Sec6.1 VIN abs32V, EN abs7V; 6.3 VIN2.7-30V/TJ-40..125C; 6.4 DBV thetaJA212.1C/W; 7.3.4 reverse protection, typical10nA and output-below1.8V caveat; 7.4 EN can float, never tie to VIN; 8.1.1/8.2.2 input bypass and output Ceff/ESR; ordering addendum exact DBVR 5-pin SOT23, DBV0005A package/land pattern. |
| Diodes SMBJ15A-13-F | https://www.diodes.com/datasheet/download/SMBJ5.0%28C%29A-SMBJ170%28C%29A.pdf | DS19002 Rev20-2 May2017 p1 suffix -13-F and cathode band; p3 SMBJ15(A/CA) electrical row: VRWM15V/VBR16.7-19.2V/VC24.4V at24A; p2 pulse assumptions, pp5-6 SMB package/land pattern. A suffix is unidirectional; CA would be bidirectional. |
| Diodes BZT52C10-7-F | https://www.diodes.com/assets/Datasheets/ds18004.pdf | DS18004 Rev38-2 October2017 p1 commercial -7-F SOD123 and cathode band; p2 C10 row 9.4-10.6V at5mA, dynamic ZZT20ohm/ZZK150ohm; PD370mW atTA25C under footnote8 versus500mW atTL75C under footnote7; p3 derating; p4 package/land pattern. Wrong DS18005/ZMM PDF was rejected, not used. |
| Littelfuse 0451002.MRL provisional | https://www.littelfuse.com/products/fuses-overcurrent-protection/fuses/surface-mount-fuses/nano-2-fuses/451 | Existing baseline research identifies exact candidate; full manufacturer PDF was previously blocked. No newly verified fuse/I2t/time-current/interrupt claim. Local KiCad NANO2-451_453 footprint only supplies a package candidate, not fuse qualification. |

## Symbol and Package Interpretation

Local Controller symbols are authored functional blocks, not downloaded manufacturer models. All eight AO4407A pins are explicitly visible; no stacked-pin omission. The diode graphic indicates D-to-S conduction. TPS709 pins have power_in IN/GND, power_out OUT, input EN and no_connect NC. Generic Device:D_Zener provides K1/A2 for both real unidirectional diodes, avoiding the bidirectional generic D_TVS symbol.

Diode package documents use cathode band/anode rather than numeric pin names: pad1=K/pad2=A is the explicit KiCad convention, independently checked against the local symbol. SOIC-8 and SOT23-5 local pad numbers/coordinates are audited against the manufacturer top-view numbering; dimensional package candidates are not PCB placement, solder-process or manufacturing approval. Passive/fuse/connector pad sets are also checked, while their exact MPN identity/rating remains unresolved where marked TBD.

Installed KiCad10.0.0 library subsets preserve original source hashes and extracted/transformed hashes in `libraries/provenance.json`; full vendored files, custom symbols, license texts and the optional-3D omission list are additionally hashed as source inputs. Original library licenses are copied from the preserved pinned trial, not reauthored. No optional SPICE model is supplied; nothing is substituted or claimed simulated.

The facts establish a plausible reviewable connection map. Ratings, transient-energy coordination, passives, thermal operation and actual-source measurements still require the gates in README.

## Watchdog Primary Documents

The following manufacturer PDFs were already retrieved and inspected during the watchdog implementation on 2026-10-03. They and their PDFKit-extracted text are preserved in evidence/. No new network retrieval or fabricated transfer log is claimed in finalization. `watchdog-pins.json` records document sections and independently authored pin/type maps; `inputs.json` hashes every exact PDF/text/source byte. The final manifest also hashes the copied evidence, and `primary-evidence.json` indexes the PDF hashes and primary URLs.

| Candidate / instances | Preserved PDF and primary URL | Recorded facts and sections |
| --- | --- | --- |
| Nexperia 74HC123PW,118 / U10 (suffix ,118 and JLCPCB assembly-library C-ID NOT yet checked against Nexperia table/JLC; LCSC lists 9,870 in stock 2026-10-14) | 74HC_HCT123.pdf, https://assets.nexperia.com/documents/data-sheet/74HC_HCT123.pdf | Rev13, 21Feb2024 pp2,4-5 PW=TSSOP16/SOT403-1 (same pinout as D): both channels, power pins and active-low reset; pp9-10 REXT/K, pp13-14 timing/startup application. Exact ,653 ordering identity previously checked against manufacturer product table 933713960653. K and active duty-current terms are typical; static ICC does not bound active monostable current. |
| TI SN74LVC1G74DCUR / U14,U22,U23 | sn74lvc1g74.pdf, https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf | SCES794G p4 DCU top view/pin table; pp6-8 input slew, Ioff/ICC, setup/hold and async clear recovery; DCUR/DCU0008A ordering/drawing. CLK1/D2/nQ3/GND4/Q5/nCLR6/nPRE7/VCC8. Clear-release aperture still unproven in this circuit. |
| TI SN74LVC1G17DBVR / U19,U21 | sn74lvc1g17.pdf, https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf | SCES351Y p3 DBV pins NC1/A2/GND3/Y4/VCC5; pp5-7 Schmitt thresholds, input/Ioff/ICC; DBVR/DBV0005A. Ioff max +/-10uA at VCC=0, VI/VO=5.5V, not zero leakage. |
| TI SN74LVC2G14DBVR / U13 | sn74lvc2g14.pdf, https://www.ti.com/lit/ds/symlink/sn74lvc2g14.pdf | SCES200O p3 DBV pins 1A1/GND2/2A3/2Y4/VCC5/1Y6; pp4-6 input recommendations, Schmitt/Ioff/ICC/delay; DBVR/DBV0006A. Raw HB and ARM inversion only, not health-gated clocks. |
| TI SN74LVC1G08DBVR / U15,U16,U24,U25 | sn74lvc1g08.pdf, https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf | SCES217AA p3 DBV pins A1/B2/GND3/Y4/VCC5; pp5-7 logic thresholds, Ioff/ICC/delay; DBVR/DBV0005A. Four combinational ANDs, no clock gating. |
| TI TPS3808G33DBVR / removed in 058 (was U17,U18,U20) | tps3808.pdf, https://www.ti.com/lit/ds/symlink/tps3808.pdf | SBVS050N p3 G33 nominal3.07V threshold; p4 DBV RESET1/GND2/MR3/CT4/SENSE5/VDD6; pp5-7 independent SENSE rating/current, POR load/ramp conditions and CT-open12-28ms release; pp10-12 operation; DBVR/DBV0006A. SENSE0-6.5V does not establish universal poweroff/ramp injection immunity. |

sn74lvc1g11.pdf was research-only in review016 and is now fitted as U40/U43/U44. Authored Watchdog symbols explicitly expose HC123 units1/2/3 and inverter units1/2/3; flip-flops, AND gates, Schmitt buffers and supervisors include all power pins in their single unit1. The independent verifier checks native units, XML names/types, physical numbering and pads. These land patterns remain manufacturing candidates, not approval.

## Executed Evidence and Limits

The historical review016 build executed syntax, exact source/XML partitions, physical pad/manufacturer maps, native unit completeness,24 ideal traces/238 assertions,four rejected equation-contract mutations,static/dynamic supply screens and edit/preservation guards. Its relocated audit exported XML/ERC. Current full-design checks are described below; neither old logic evidence nor primary evidence substitutes for the new executed results.

power-baseline-connectivity.json and power-baseline.kicad_sch retain review006 electrical/native evidence. Checks preserve14 definitions,six partitions and91 native objects including UUIDs,pins,symbols,geometry/wires;title scope/revision and added PROTECTED_12V/SAFE/GND consumers are accepted. Current audit finds review006's project-settings file differs from its sealed hash:138/139 match;**historical seal fails**,old artifacts/manifest are not repaired. Review016 matches all213 hashes. Before/after new-build hashes prove no old-file writes during this finish.

The ideal topology permits HC123 startup Q on reset release but requires genuine EDGE_SEEN before qualification. Default-off qualification, fault masking, raw ARM storage and no heartbeat-only re-arm are logical evidence only. Clock/clear aperture,metastability,near-expiry clear width,MR acceptance,power ramps,RC bounds and physical shutdown remain unproven in the full design. No analog simulation,bench run or fabrication approval.

## Completion Evidence

Existing PDFs below were retrieved during the unfinished completion work and are preserved/hashed in every new snapshot. No transfer log is invented. The finish reran PDFKit extraction for AO3400A,2N7002,SN74LVC1T45,TPS22918. `completion-pins.json` records independently authored physical-number/name interpretations and remaining limits.

| Candidate | Preserved primary | Facts and limits |
| --- | --- | --- |
| AP63205WU-7 | ap63205.pdf | DS41326:FB1/EN2/VIN3/GND4/SW5/BST6;fixed5V;EN may connect VIN;nominal values not Ceff/inductor/thermal qualification |
| AO3400A Q40/Q42/Q43 | ao3400a.pdf | Rev3.1 p1/p2:48mohm max at2.5V,Vgs abs+/-12V,Vds30V;Q42/Q43 replace 2N7002 whose Rds is specified at5V/10V,not3.3V;clamp/ramp/hot-load gates remain |
| TPS22918DBVR | tps22918.pdf | VIN1/GND2/ON3/CT4/QOD5/VOUT6;active-high ON;absVIN/VOUT/ON6V;QOD100R/CT1n;not reverse blocking;external energy/discharge/thermal open |
| SN74AHCT1G125DBVR | sn74ahct1g125.pdf | OE1/A2/GND3/Y4/VCC5; VIH min 2V at VCC 4.5-5.5V (3.3V GPIO drive OK); OE tied low; replaces SN74LVC1T45DBVR |
| ULN2003APWR | uln2003a.pdf | Inputs1-7/emitter8/COM9/outputs16-10;flyback COM switched STEP;500mA single channel is not package approval;installed winding and3.3V drive open |
| TCA9546APWR | tca9546a.pdf | Removed in revision 040 (two Pi I2C buses); retained as historical evidence for reviews up to 039 |
| SS14-13-F D42 | No correct verified PDF | Existing `/tmp/allsky-ss14.pdf` was DS23001/1N5817-19 and rejected;bounded SS12-SS16 URL returned404;wrong URL removed from BOM;no identity/energy/6V-clamp guarantee |

2n7002.pdf remains rejected-candidate evidence,not a fitted part. Q41 uses the verified AO4407A map but S=input/D=fan. D40 cathode=source/anode=gate;Q42 sinks through1k. Q43 gate=tach/source=GND/drain=PI_TACH with Pi-only pullup. Logical tests do not prove ramp leakage,tach levels or fan sustained-OVP survival.

## Full-Design Artifacts

The build executes six validators,physical-XML watchdog traces,2,048 output vectors/ten mutations,corrected SAFE screen,PCB association/parity and no-routing checks. Relocated XML/ERC/DRC uses project-relative libraries;all findings,unconnected items,ignored/excluded settings and board configuration are retained. Every native schematic sheet is rendered;placement uses native footprints with actual DRC pad-endpoint airwires,not routed copper. No manufacturing approval.

watchdog-baseline/ preserves exact review016 connectivity,three native sheets and its manifest. Original component definitions/terminals and sheet IDs remain;three Pi labels become global with exactly recorded branch wire/junction additions and label movement. New-package audit checks every old006/016 file hash without modifying either package. Root hierarchy/source-title changes are intentional.

raspberry-pi5.pdf was text-extracted and visually inspected:58x49mm mounting rectangle,3.5mm edge margins,Pi85x56mm outline, header centred at y=3.5mm. With the standard2.54mm40-pin grid, controller socket pin1=(8.37,4.77), pin2=(8.37,2.23); all40 native pad coordinates are independently checked. User's2026-10-03 four-corner direction supersedes the65x128mm/two-hole proposal with a fixed65x56mm outline and four2.7mm NPTH holes. See mechanical-direction.md. The official drawing explicitly says approximate/reference only and not production data; this is not dimensional or installed stack approval.

poe-m2-hat-plus-b-size.jpg remains approximate stack evidence. Bottom SOIC/SOT/passive placement needs measured gap and exact MPN heights against a provisional2mm body-plus-solder envelope, plus assembly/deflection allowance. Socket height,enclosure,SSD/transformer/heatsink,12V access and wire bends are unconfirmed. User-confirmed PoE M.2 HAT+ (B),JX PDI-2205MG and5V28BYJ-48 do not supply current/fit measurements. No old evidence,requirement or sealed review is rewritten.

SAFE14.582327mA combined screen is estimated,not a guaranteed20mA bound. Added logic/driver loads included;sensors excluded by topology;specified testpoints separated from assumptions. Shared PoE/Pi/SSD margin,servo stall,motor winding,fan maximum and primary timing/supply/thermal/fit gates remain open in README.md.

## Revision 058 note (2026-10-07): supervisors removed, values unified

U17/U18/U20 (TPS3808), U11, R13, D41 and bypass caps C12/C18/C19/C21 are no longer fitted; the TPS3808 row above and its manufacturer map are historical (the tps3808.pdf stays under evidence/, unused). U19 now reads PI_3V3 directly: SN74LVC1G17 VT+ is 1.48-1.92V and VT- 0.89-1.2V at VCC=3V (SCES351Y p6 Table 5-1), so it detects loss of the Pi rail, not a 3.07V brownout. The qualifier delay is R14 100k + C27 100n into U21: tau 10ms, about 8.2ms to VT+ nominal and 5.1-12.6ms with R +/-5%, C +/-20%, SAFE +/-2% and VT+ interpolated between the 3V and 4.5V rows (`watchdog-traces.json` qualifier_rc). The model now treats SAFE loss as all gates, the flip-flop and the timer unpowered (16 cases, 253 state vectors, 79 assertions). The tach gate divider R58/R59/R60 (100k each) limits TACH_GATE to about 4V at 12V, inside the AO3400A 12V Vgs absolute maximum, so D41 is not needed; fan tach pull-up current becomes about 120uA and the Noctua tach output must be confirmed to tolerate a 100k pull-up to 12V. No new datasheet retrieval; no analog or bench validation.

## Revision 057 note (2026-10-06): arming removed

User direction removed arming. U12 (PI_ARM Schmitt), U22/U23 (READY/ARMED flip-flops), U24 (ARM_QUAL AND), R12, TP11 and bypass caps C13/C23-C25 are no longer fitted; the U12/U22/U23/U24 evidence rows above describe parts of the earlier revisions. PERMIT is U25 = HEALTH_CLR_N AND QUAL_OK; U13's second Schmitt channel is unused (input grounded, output open). The ideal event model now covers startup, rail/timeout faults with stuck heartbeat levels, timeout phase offsets and the qualifier release aperture (16 cases, 253 state vectors, 79 assertions); it is topology-derived logic only, with no new datasheet facts and no analog or race proof. With arming gone permission returns automatically after genuine heartbeat edges and the qualifier delay.

## Revision 051 note (2026-10-06)

User direction replaced the fuse, SMBJ15A TVS, reverse-polarity P-FET orientation and all per-output gating with a single PERMIT-controlled high-side switch. The F1 (0451002.MRL), D2 (SMBJ15A-13-F), D42 (SS14), U40-U51 and TPS22918 evidence rows above describe parts that are **no longer fitted**; the PDFs stay in `evidence/` because earlier sealed packages reference them. Q1 keeps the verified AO4407A pin map (S1-3/G4/D5-8, body diode D-to-S) but is now oriented S=raw input, D=switched load, so the diode blocks input-to-load conduction when off; Q2 is AO3400A (same verified G1/S2/D3 map as Q40/Q42/Q43). No new datasheet facts were retrieved: the switch's gate slew, inrush, Vgs margin with R1/R2/D1, short-circuit behavior behind Q1 and survival of input transients or miswiring without a fuse/TVS/polarity protection are unqualified calculations/assumptions, not evidence. The SAFE screen figure above is the 040 value; the 051 figure is in `supply-budget.json` (0.907mA static, 4.768mA with typical/assumed dynamic additions) after the gating ICs, output pulldowns and ULN input allowance left the SAFE rail.