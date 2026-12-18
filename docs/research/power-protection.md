# Controller Board Power and Protection Research

Session date: 2026-10-02. Actual environment lookup timestamp: 2026-10-02T09:08:40Z; subsequent returned JLCPCB timestamps extended through 09:14:40Z.
Status: research only; no final part decisions, schematic approval, or requirements changes.
**Architecture approval after research:** AP63205WU-7 is the working converter candidate with discrete fuse/reverse-MOSFET/TVS input protection. Local 5V is for servo and stepper only; watchdog logic uses a separate unswitched 12V-derived 3.3V supply. Exact protection/passive parts, thermal performance, and combined PoE adequacy remain unapproved pending design and bench checks. The comparison below remains research evidence, not a finalized BOM.
**Subsequent user decisions:** retain the FLX fan with an accepted exception to its published -10C operating minimum; -20C operation is not manufacturer-qualified. Exact watchdog timing is relaxed, with approximately 2 seconds remaining a design target. Earlier strict deadline and fan-resolution statements below are historical; power-budget and converter limitations are unchanged.
Baseline: spec.md; terminology: GLOSSARY.md; guidance: domain.md.
Evidence labels: **Verified** means retrieved primary manufacturer data or exact JLCPCB listing; **Calculated** means arithmetic from stated inputs; **Assumed** is a screening scenario; **Gap** is unresolved.
Electrical facts below come from manufacturer-authored documents, not distributor parametric descriptions. Listing evidence establishes catalog identity only, not electrical performance.

## Findings and Boundaries

- **Verified:** Micro One's ME3116 family catalog specifies 1A, not 2A; its V04 manufacturer datasheet maps version A, package M6, and environmental suffix G to ME3116AM6G. [M1][M2][J1]
- **Verified:** ME3116AM6G is an asynchronous buck needing a freewheel diode; AP63205WU-7 is a fixed-5V, 2A synchronous buck. Neither rating proves performance on this compact PCB at 60C. [M2][M3]
- **Conclusion:** A verified inexpensive ME3116-based 5V/2A arrangement cannot be claimed. Retain it as a 1A comparison, not a way to satisfy or reduce the baseline's 2A target. [M1][M2]
- Two practical 2A-target arrangements are therefore compared: discrete input protection plus AP63205, and programmable eFuse protection plus AP63205; the ME3116 branch is evaluated within the discrete arrangement.
- **Calculated:** At nominal full local output, only 7.28-8.51W remains from the advertised 25W budget for the Pi, SSD, USB camera, and auxiliary losses, assuming 85-95% buck efficiency. [M6][M7]
- **Gap:** The exact Waveshare source, guaranteed 12V tolerance, ripple, startup overshoot, transient energy, available PoE power, and enclosure-temperature derating remain unverified. spec.md
- **Verified gap:** Noctua now publishes -10 to +70C operation for NF-A6x25 FLX, not -20C operation; its -20C storage limit is not an operating qualification. [M7]
- No heater load shedding is introduced. Servo and focus actuator are non-simultaneous, but the heater and fan remain included during either motion load. spec.md

## Source and Shared Budget

**Verified:** Waveshare advertises 12V/2A maximum, GPIO 5V/4.5A maximum, and 25W combined 12V-plus-5V output; the separate maxima are not additive. [M6]
**Verified:** Noctua lists 12V rated voltage, 0.08A/0.96W maximum input, 7V starting voltage, and 13.2V maximum operating voltage for the FLX model. Startup pulse amplitude is not specified there. [M7]
**Baseline:** Heater is 12V/5W; local converter target is 5V/2A; camera is Player One Neptune-C II on USB; no measured camera, servo stall, stepper, SSD, or Pi worst-case demand is available. spec.md
**Calculated:** Nominal heater resistance is $12^2/5=28.8\ \Omega$ and current is $5/12=0.4167\ A$; actual resistance tolerance and temperature coefficient are unknown.
For an assumed resistive heater, $P_H=V_{12}^2/R_H$; nominal 5W is not its guaranteed worst-case power at maximum source voltage and minimum resistance.
**Assumed:** Buck efficiency $\eta=0.85$ to $0.95$ is a planning bracket, not a guaranteed ME3116 or AP63205 efficiency specification.

| Calculated at nominal 12V, local output 10W | 85% efficiency | 90% efficiency | 95% efficiency |
| --- | --- | --- | --- |
| Buck input power, $10/\eta$ | 11.765W | 11.111W | 10.526W |
| Buck stage loss, $10(1/\eta-1)$ | 1.765W | 1.111W | 0.526W |
| Heater + fan + buck input | 17.725W | 17.071W | 16.486W |
| Nominal controller input current before auxiliaries | 1.477A | 1.423A | 1.374A |
| Shared budget residual before auxiliaries | 7.275W | 7.929W | 8.514W |

The source-side bound is $P_{Pi}+P_{SSD}+P_{camera,USB}\le25-5-P_F-10/\eta-P_{aux}-P_{protection}$, with $P_F=0.96W$ at the published nominal fan rating. [M6][M7]
Measure camera power at USB and include it once in the Pi-side rail total; do not add it again when measuring total Pi-rail power.
Heater/fan startup, buck capacitor charging, stalled motion, and source derating can lower that residual further; no positive worst-case margin has been established.
The 12V rail's 2A ceiling also applies independently: $I_{12,max}\ge V_{12,max}/R_{H,min}+I_{F,max}+P_{5,max}/(V_{buck,min}\eta_{min})+I_{aux}$ must be demonstrated, not assumed.

## Exact Converter Evidence

| Manufacturer fact | ME3116AM6G | AP63205WU-7 |
| --- | --- | --- |
| Identity | ME3116 family, A version, M6 SOT23-6, G environmental suffix | AP63205 fixed 5V; WU TSOT26; -7 tape/reel |
| Recommended input | 4.75-40V | 3.8-32V |
| Input absolute maximum | 45V | 35V DC; 40V for 400ms only |
| Published output capability | Up to 1A | 2A continuous, subject to thermal design |
| Switching frequency | 550kHz typical; guaranteed min/max not supplied | 1.1MHz typical; spread spectrum +/-6%; base-frequency min/max not supplied |
| Feedback/output limits | 0.788-0.812V reference | 4.95-5.05V in CCM |
| High-side peak limit | 1.2A typical; min/max not supplied | 2.5/2.8/3.1A min/typ/max |
| Power path | Asynchronous; high-side resistance 0.9 ohm typical | Synchronous; HS 125mOhm, LS 68mOhm typical |
| Temperature scope | Recommended junction -40 to +125C | Ambient -40 to +85C; thermal analysis still necessary |
| Evidence | V04 pp.1-4, 9-10 [M2] | DS41326 Rev.3-2, November 2024, pp.4-5, 13, 16 [M3] |

**Document provenance:** ME3116 V04 is manufacturer-authored, retrieved from the PDF download on C97643; the current manufacturer page exposes an overview image rather than the full PDF. Use [J1]'s download to retrieve it, not an expiring signed URL. [M1][M2][J1]
V04 contains confusing SW/BS labels and conflicting EN wording; p.3 gives EN absolute maximum 6V while p.10 says keep EN below 5V and enables from 1.5V. Obtain clarification before wiring EN; never tie it directly to 12V. [M2]
Its p.9 example feedback resistors also do not exactly produce 5V using the stated 0.8V equation; calculate the divider rather than copying the example. [M2]
AP63205 p.4 gives 160C absolute junction maximum and p.5 160C typical shutdown, but pp.11-12 describe 150C shutdown and a 125C thermal-design ceiling. Resolve this inconsistency; use 125C for conservative screening, not shutdown as a design target. [M3]
ME3116, ME3116AM6G, ME3110, and AP63205QWU-7 are not interchangeable identities. No unverified alternate suffix inherits these ratings. [M1][M2][M3]

## Arrangement A: Discrete Protection

```text
12V pads -> F1 fuse -> Q1 reverse PMOS -> protected 12V bus
                                      +-> TVS to ground + input bulk/ceramic
                                      +-> independently gated heater and fan
                                      +-> buck -> local 5V -> gated servo / focus driver
                                      +-> independent low-current 3.3V watchdog supply
Pi 5V remains separate; ground is common; power-off-safe signal interfaces required.
```

Candidate Q1 is Alpha & Omega AO4407A; drain faces fused input, source faces protected bus so its body diode permits initial forward charging. Gate pull-down, gate-source pull-up, and a gate-source Zener/resistor network require design and transient checks.
**Verified:** AO4407A is -30V VDS, +/-25V VGS; maximum RDS(on) is 13mOhm at -10V/25C and 17mOhm at -6V/25C. Do not substitute another manufacturer's identically named part. [M4][J4]
**Calculated screening:** At 1.477A and 13mOhm, Q1 loss is 28mW and drop 19mV; assumed doubled hot resistance gives 57mW/38mV, not a guaranteed hot bound. [M4]
A single reverse PMOS is not a guaranteed reverse-current blocker when enhanced; evaluate a back-to-back pair or ideal-diode control if externally energized outputs can drive the input.
Candidate TVS is Diodes SMBJ15A-13-F, cathode to protected bus; downstream placement avoids deliberate forward conduction during reverse input, but exposes Q1 to raw-input stress before clamping. [M5]
**Verified:** Its standoff is 15V, breakdown 16.7-19.2V, maximum clamp 24.4V at 24A; these are specified pulse conditions, not a 24.4V limit for arbitrary energy/current/temperature. [M5]
**Calculated:** Room-temperature table margin is 20.6V to ME3116 VIN absolute maximum, 10.6V to AP63205 DC absolute maximum, but only 5.6V to Q1's 30V magnitude. This does not prove Q1 surge/reverse survival. [M2][M3][M4][M5]
Require $V_{source,max}<V_{RWM}$ and $V_{clamp,max}(I,T)+L_{loop}di/dt+overshoot<V_{abs,min}$ for every exposed component; use a higher-voltage reverse device if that test cannot pass.
A nominal 12V TVS is not a 12V clamp: the same Diodes table gives SMBJ12A 19.9V maximum clamp; it cannot protect an 18V-absolute-maximum converter by name alone. [M5]
Neither TVS protects the fan's 13.2V operating ceiling against sustained overvoltage. Arrangement A needs a verified bounded source or a separate overvoltage disconnect; that condition is unresolved. [M7]
F1 candidate family is Littelfuse 451 fast-acting surface-mount fuse; 0451002.MRL is an exact assembly-listed candidate, not an approved fuse value. Manufacturer full-PDF retrieval was blocked, so exact time-current, derating, interrupt, and I2t ratings remain unverified. [M8][J7]
At calculated 1.477A input, a hypothetical 2A fuse is already at 74% nominal loading before auxiliaries; temperature, pulse endurance, and source fault current must govern selection.
The PoE source may fold back before F1 clears. Verify cable/trace protection and TVS survival through source restart cycles; do not claim fuse/TVS coordination from their nominal ratings.
With ME3116AM6G this is a practical 1A experimental branch only. With AP63205 it is a practical 2A-target branch, conditional on source, transient, thermal, and fuse validation. [M2][M3]

## Arrangement B: Programmable eFuse

```text
12V pads -> backup fuse -> input TVS + ceramic -> TPS26600PWPR -> protected bus
                                                            +-> heater/fan gates
                                                            +-> AP63205 -> local 5V gates
                                                            +-> watchdog 3.3V supply
```

**Verified:** TPS26600PWPR uses integrated back-to-back FETs, reverse input protection/reverse-current detection, programmable UVLO/OVP, current limiting, dVdT ramp, and selectable fault modes; operating input is 4.2-60V and absolute input range -60 to +62V. [M9]
Select the TPS26600 cut-off behavior for evaluation, not TPS26602's fixed 36-40V clamp: that clamp is incompatible with AP63205's 35V DC absolute maximum. [M3][M9]
Do not leave UVLO at its factory approximately 14.9V rising setting for a 12V source; use external UVLO/OVP dividers. Example 10V UVLO is only a bench starting point, not an approved threshold. [M9]
**Verified:** External OVP rising threshold is 1.17-1.225V, typically 1.19V; cut-off delay is typically 6us with specified overdrive, not an instantaneous surge clamp. [M9]
**Calculated screening:** A nominal 12.5V OVP with independent +/-1% divider resistors gives approximately 12.05-13.13V rising thresholds using conservative ratio-error bounds, before leakage/temperature effects. [M9]
That leaves only about 0.07V below the fan's 13.2V ceiling and may trip a legitimately high 12V source. Better resistor accuracy, source characterization, delay/overshoot analysis, or a separate fan protector is needed; no threshold is finalized. [M7][M9]
**Verified:** RILIM=8kOhm gives 1.425/1.5/1.575A min/typ/max under TI's stated test conditions; 5.36kOhm gives 2.11/2.23/2.35A, exceeding the source's 2A advertised rail rating. [M6][M9]
**Calculated:** A 1.5A setting can nuisance-limit the nominal 1.477A load because its minimum is 1.425A; a larger setting is not automatically compatible with source or wiring. RILIM tolerance and inrush must also be included.
**Verified:** Total FET resistance is 150mOhm typical and 250mOhm maximum across the electrical-table temperature range; current-limiting latch mode uses 402kOhm from MODE to RTN. [M9]
**Calculated:** At 1.477A, conduction loss is 0.327W typical or 0.545W at 250mOhm, with drops 0.222/0.369V. Buck current rises as its input falls, so these are first-pass values requiring iteration.
Include input/output bypass, dVdT capacitor, RILIM, MODE resistor, UVLO/OVP dividers, FLT pull-up, and optional IMON burden resistor; TI lists at least 0.1uF input/output capacitance and 10nF minimum dVdT capacitance. [M9]
**Calculated screening:** Charging an assumed 100uF bus to 12V in 10ms adds 0.12A; even this can exceed a marginal trip setting. Ramp and hot-start energy must be checked against TI's SOA/thermal guidance. [M9]
Input TVS still needs raw-input pulse/reverse-polarity analysis. A unidirectional TVS before the eFuse conducts under reverse input; coordinate its forward current with the backup fuse, or qualify a bidirectional equivalent separately.
Latch-off limits repeated fault energy but is not the actuator arm latch. Loss of control must clear a separate arm latch; restored heartbeat or eFuse restart must not re-arm outputs. spec.md

## External BOM and Worst-Case Screening

For both converters, use $\Delta I_L=V_O(1-V_O/V_I)/(Lf)$, $I_{pk}=I_O+\Delta I_L/2$, and $I_{L,rms}=\sqrt{I_O^2+\Delta I_L^2/12}$ in continuous conduction. [M2][M3]
**Assumed:** Calculations below use nominal 12V input, 5V output, and unsaturated inductance; they are not complete worst-case proofs.

| External item | ME3116AM6G comparison branch | AP63205 2A-target branches |
| --- | --- | --- |
| Inductor starting value | 15uH within manufacturer 6.8-15uH guidance | Manufacturer table recommends 4.7uH; compare 6.8uH experimentally |
| Nominal ripple | 0.354A at 550kHz | 0.564A at 4.7uH/1.1MHz; 0.390A at 6.8uH |
| Nominal load peak | 1.177A at 1A; 2.177A at hypothetical 2A | 2.282A at 4.7uH; 2.195A at 6.8uH |
| Input ceramic starting value | 10uF plus local high-frequency bypass | 10uF plus local high-frequency bypass |
| Output ceramic starting value | 22-100uF manufacturer guidance; evaluate 2 x 22uF | Manufacturer table: 2 x 22uF |
| Bootstrap capacitor | 0.15uF or larger manufacturer guidance | 100nF manufacturer recommendation |
| Feedback | Rbottom=2kOhm, Rtop=10.5kOhm example | FB connects to regulated output; no output divider |
| Freewheel diode | Diodes B340A-13-F comparison candidate | None; low-side FET integrated |
| Sources | [M2][M10] | [M3] |

**ME3116 limits:** The hypothetical 2.177A peak is far above its 1.2A typical limit; even the 1A example has only 23mA to that typical value, with no guaranteed minimum or frequency tolerance. [M2]
At the datasheet's 6.8uH illustration, calculated ripple is 0.780A and 1A-load peak 1.390A: copying its illustration does not prove full-load operation. [M2]
The example divider yields nominal 5V; reference +/-1.5% plus two assumed +/-1% resistors produces about 4.843-5.162V, before bias, resistor temperature drift, and wiring drop. [M2]
**AP63205 tolerance scenario:** With assumed -20% L and only the specified -6% frequency jitter, 4.7uH ripple becomes 0.750A, peak 2.375A, leaving 0.125A to the guaranteed 2.5A minimum peak limit. [M3]
At 32V input the same assumed corners give about 1.085A ripple and 2.543A peak, exceeding that minimum; 2A capability does not apply blindly across all BOM/input corners. [M3]
Neither frequency's complete min/max nor source voltage corners are known. Use $V_{I,max},V_{O,max},L_{min}(I,T),f_{min}$ in the final bound; include current-sense delay and load-step overshoot.
For AP63205, normal-load Isat must exceed calculated peak; fault screening additionally calls for Isat above the 3.1A maximum HS limit plus delay overshoot. A 4A-hot Isat target is an assumption, not a selected inductor. [M3]
Check LS valley maximum 3.9A and actual short-circuit waveforms too; HS peak-limit coverage alone does not prove saturation avoidance during every fault. [M3]
Require Irms at temperature above about 2.01A in the 4.7uH nominal case; an assumed 50mOhm DCR yields about 0.201W copper loss, before hot resistance and core loss.
**Capacitor screening:** $C_{eff}=C_{nom}(1-tolerance)k_{bias}k_T$; assumed 44uF, -20%, 50% bias retention, and 85% temperature retention gives only 14.96uF. These factors are not verified capacitor data.
At AP63205's 0.750A scenario ripple, 14.96uF and assumed 10mOhm ESR give approximately 13.6mV switching ripple using $\Delta I_L[ESR+1/(8fC)]$; layout and PFM ripple are excluded. [M2][M3]
A separate assumed 1.5A step lasting 100us before converter response causes about 10V droop with that capacitance; holding droop to 0.25V would require roughly 600uF, illustrating why real servo waveforms and loop response matter.
Do not blindly add 600uF: qualify ESR, stability, startup, inrush, and output-switch discharge. Use manufacturer DC-bias curves for the exact ceramic MPN and ESR curves for any bulk capacitor. [M2][M3]
Input capacitor RMS current is approximately $I_O\sqrt{D(1-D)}=0.986A$ at 2A/12V-to-5V; AP63205 guidance calls for rating above half full-load current. [M3]
Use input capacitor voltage ratings exceeding the measured clamp plus overshoot, not just nominal 12V; 35V or 50V ceramics are candidates, not approval. Output voltage ratings and effective capacitance at 5V likewise need exact-MPN verification.
**Verified diode:** B340A-13-F is 40V VRRM, 3A at 100C terminal, and 0.50V maximum forward drop at 3A/25C; average rating is not its allowable dissipation on a tiny board. [M10]
Calculated diode average current is $(1-D)I_O=0.583A$ at 1A, or 1.167A for hypothetical 2A; assumed 0.5V drop gives 0.292/0.583W before leakage. [M2][M10]
ME3116's typical switch conduction alone is approximately $I_O^2DR_{on}=0.375W$ at 1A or 1.50W at hypothetical 2A, excluding ripple, switching, diode, and inductor loss. [M2]
AP63205's typical switch conduction estimate is about 0.368W at 2A using its published resistances; these are not maximum hot RDS(on) guarantees. [M3]
AP63205 publishes 89C/W thetaJA with stated FR-4/2oz test conditions. A conservative 125C design target at 60C allows about 0.73W IC loss at that thetaJA; total stage loss cannot all be assigned to the IC. [M3]
The report's 0.526-1.765W stage-loss bracket therefore does not establish junction temperature. Measure IC/inductor/diode/eFuse heating on the real narrow board and enclosure; manufacturer layout recommends 2oz copper and a large ground heat-spreading region. [M3]
**BOM gaps:** Exact inductors, ceramic/bulk capacitors, Zener, divider resistors, actuator switches, watchdog regulator, and output clamps are not selected; manufacturer corner data and JLCPCB C IDs/stock/classes for these remain unknown.

## Assembly Evidence and Cost Scope

Exact returned pages below explicitly identify manufacturer, MPN, C ID, SMT assembly, and Economic/Standard PCBA. Stock is a lookup snapshot, not reservation or approval. [J1][J2][J3][J4][J5][J6][J7][J8]

| Exact candidate | JLCPCB page | Observed stock | Observed class | Observed 1-piece price |
| --- | --- | --- | --- | --- |
| Micro One ME3116AM6G | [C97643][J1] | 3,661 | Extended | USD 0.1746 |
| Same MPN, separate listing | [C427569][J8] | 0; pre-order | Extended | Estimated USD 0.0797 |
| Diodes AP63205WU-7 | [C2071056][J2] | 36,420 | Extended | USD 0.4113 |
| TI TPS26600PWPR | [C544399][J3] | 4,876 | Extended | USD 1.6208 |
| Alpha & Omega AO4407A | [C16072][J4] | 23,562 | Extended | USD 0.3494 |
| Diodes SMBJ15A-13-F | [C135046][J5] | 3,149 | Extended | USD 0.2280 |
| Diodes B340A-13-F | [C85098][J6] | 185,482 | Extended | USD 0.0844 |
| Littelfuse 0451002.MRL | [C99547][J7] | 25,212 | Extended | USD 0.3394 |

Calculated listed-component subtotal: ME3116/discrete USD 1.18, AP63205/discrete USD 1.33, AP63205/eFuse USD 2.60, each excluding passives, extra gates, assembly fees, shipping, and unverified protector additions. [J1][J2][J3][J4][J5][J6][J7]
The ME subtotal buys a 1A comparison, not equivalent 2A capability. An exact LCSC listing alone does not establish JLCPCB assembly availability; no C IDs were inferred from LCSC.
Initial search pages sometimes reported zero before hydration; AP63205 and TVS were resolved through the browser and then exact pages. A mismatched AP lookup was rejected; its C ID is not used as candidate evidence.

## Supply Domains and Fault Acceptance

Candidate watchdog/arm logic supply is a small always-present 3.3V regulator from the protected 12V bus, upstream of actuator gates and independent of actuator 5V collapse; its exact IC, input rating, power, and listing are gaps.
Pi 3.3V may serve Pi-side logic only. With 12V present while Pi is off, watchdog inputs must not float, actuator gates must stay off, and GPIO/tach/I2C/servo interfaces must not feed the unpowered Pi through pull-ups or protection diodes. spec.md
Test both domains independently: Pi on/12V off, 12V on/Pi off, both off, and every order of restoration. Keep local 5V physically separate from Pi 5V; GPIO isolation or verified powered-off protection is needed. spec.md
Brownout/reset must clear the arm latch; a powered-down watchdog must leave hardware pull-downs/off-state gate bias effective. Do not rely solely on software, buck EN, or absence of servo pulses. spec.md
Actuator suppression needs local recirculation paths at focus-driver coils, fan-switch transients verified with tach connected/disconnected, and servo-rail bulk/clamping suitable for measured regenerative events; input TVS alone is insufficient.
The heater is nominally resistive; a shorted heater MOSFET can sustain approximately 0.42A/5W without exceeding an ordinary input fuse or eFuse threshold. The declined independent thermal cutoff is not reinstated; this residual risk remains. spec.md

Proposed bench acceptance criteria below are research gates, not amendments to requirements; instrument voltage/current at the input pads, buck pins, output connector, and both Pi rails.
1. Start without Pi/camera/actuators on a fused, current-limited laboratory supply; verify orientation, shorts, zero-load regulation, default-off gates, and polarity before increasing current.
2. Replace actuators with an electronic load; step through 0/0.5/1/1.5/2A for AP63205, but cap ME3116 testing at its verified 1A rating. Record efficiency, peak inductor current, ripple, and startup/soft-start at several source voltages.
3. Qualify exact capacitor bias curves and inductor hot Isat/Irms; measure rail transients using short probe grounds. Proposed AP connector gate: 4.75-5.25V including load-step extremes, tightened if actuator specifications require it.
4. Soak the assembled narrow PCB at +60C in representative enclosure airflow, heater/fan on, and maximum intended motion load; require stable regulation, no thermal cycling, and margin below manufacturer operating limits, using 125C buck-junction screening pending clarification.
5. Cold-start the controller at -20C in a dry chamber, avoid condensation during transfer, and repeat capacitance/startup/load tests. Fan operation there remains outside its published -10C minimum and needs separate resolution, not just a successful sample test. [M7]
6. Apply measured servo start/stall pulses and focus-actuator patterns separately, heater at full duty throughout; start on dummy loads and use bounded short stall intervals consistent with actuator documentation. Reject reset, sustained current limit, or unsafe temperature rise.
7. Sweep input down/up across programmed UVLO and source dropout; test hot restart and repeated PoE-like brownout. Require outputs off on invalid logic supply, no chatter-induced re-arm, and explicit re-arm after recovery.
8. Test output and branch shorts initially with low energy/current limits; capture current-limit/hiccup or latch timing, inductor peak, switch heating, fuse behavior, and source foldback/retry. Never assume a current-limited source will clear a fuse.
9. Test reverse polarity incrementally with electronics disconnected where appropriate; characterize TVS forward current and Q1/eFuse stress before full nominal reverse voltage. Stop before any verified electrical/thermal limit is approached.
10. Apply controlled hot-plug/load-release pulses only after defining source impedance and pulse energy; accept only clamp-plus-overshoot below every exposed absolute maximum and normal bus voltage within the fan's 13.2V ceiling. [M2][M3][M4][M5][M7][M9]
11. Exercise all Pi/12V power sequences, GPIO high/low/disconnected, fan tach connected, and servo unplug/replug. Require no unintended rail rise/backfeeding, default-off behavior, timeout within 2 seconds, and no automatic re-arm. spec.md
12. Finally measure simultaneous real-source 5V and 12V power during Pi CPU load, SSD I/O, Neptune-C II USB capture, heater, fan, and the larger motion load; integrate peaks and average power without double counting USB devices. Reject any source-budget excess or Pi undervoltage.

## References

[M1]: https://www.microne.com.cn/%e9%99%8d%e5%8e%8bdc-dc%e8%bd%ac%e6%8d%a2%e5%99%a8 "Micro One buck catalog; ME3116 1A row"
[M2]: https://www.microne.com.cn/product/119.html "ME3116 primary product page; manufacturer V04 full PDF retrieved through J1 Download, pp.1-4 and 9-10"
[M3]: https://www.diodes.com/datasheet/download/AP63200-AP63201-AP63203-AP63205.pdf "AP6320x DS41326 Rev.3-2, November 2024"
[M4]: https://www.aosmd.com/sites/default/files/res/datasheets/AO4407A.pdf "AO4407A Rev.11.1, March 2024"
[M5]: https://www.diodes.com/datasheet/download/SMBJ5.0%28C%29A-SMBJ170%28C%29A.pdf "SMBJ DS19002 Rev.20-2, May 2017; retrieved document title extends to SMBJ200A"
[M6]: https://www.waveshare.com/poe-m.2-hat-plus-b.htm "Waveshare product ratings and shared 25W budget"
[M7]: https://www.noctua.at/en/products/nf-a6x25-flx/specifications "Official FLX electrical and operating-temperature specifications"
[M8]: https://www.littelfuse.com/products/fuses-overcurrent-protection/fuses/surface-mount-fuses/nano-2-fuses/451 "451 family primary page; linked full PDF retrieval blocked with HTTP 403"
[M9]: https://www.ti.com/lit/ds/symlink/tps2660.pdf "TPS2660x SLVSDG2G Rev.G, December 2019, electrical tables pp.6-9"
[M10]: https://www.diodes.com/datasheet/download/B340A.pdf "B320A-B360A DS30891 Rev.19-2, April 2026"
[J1]: https://jlcpcb.com/partdetail/MICRONE_NanjingMicroOneElec-ME3116AM6G/C97643
[J2]: https://jlcpcb.com/partdetail/DiodesIncorporated-AP63205WU7/C2071056
[J3]: https://jlcpcb.com/partdetail/TexasInstruments-TPS26600PWPR/C544399
[J4]: https://jlcpcb.com/partdetail/AlphaOmegaSemicon-AO4407A/C16072
[J5]: https://jlcpcb.com/partdetail/DiodesIncorporated-SMBJ15A_13F/C135046
[J6]: https://jlcpcb.com/partdetail/DiodesIncorporated-B340A13F/C85098
[J7]: https://jlcpcb.com/partdetail/Littelfuse-0451002MRL/C99547
[J8]: https://jlcpcb.com/partdetail/MICRONE_NanjingMicroOneElec-ME3116AM6G/C427569
