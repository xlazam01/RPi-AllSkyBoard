# Hardware Watchdog Research

Lookup date: 2026-10-02 (nominal session date). Research only: no parts selected, schematic approved, or baseline changed.
**Architecture approval after research:** develop the HC123 topology as the working watchdog prototype, with hardware arm storage, startup/reset conditioning, and an unswitched 12V-derived 3.3V supply. Exact logic, timing parts, and the completed circuit remain unapproved; startup, re-arm races, power sequencing, back-powering, and actual shutdown must be validated. Earlier candidate comparisons are retained as research history.
**Subsequent user decision:** exact watchdog timing is no longer mandatory. Approximately 2 seconds remains a design target rather than a guaranteed deadline. The deadline analysis below records the earlier requirement; a missing guaranteed HC123 timing coefficient is now a characterization uncertainty, not by itself a rejection criterion. Reliable timeout on stuck-high/low, boot-off behavior, all-output gating, and explicit hardware re-arm remain required. No timer or topology has been selected.
Scope: two practical conceptual topologies; manufacturer guarantees, assembly listings, assumptions, and unresolved checks are separated below.
Local context: baseline, glossary, and domain rules; no ADR directory was present.
The baseline requires continuing heartbeat edges, all-output shutdown within 2 seconds of loss of control, and explicit re-arming after recovery.
The progressing Pi service, not actuator PWM or MQTT traffic, supplies heartbeat; heater measurement validity remains a separate interlock. baseline

## Summary and Evidence Status

| Candidate topology | Practical merit | Principal unresolved item |
| --- | --- | --- |
| A: TPS3431 plus hardware arm/qualification logic | Factory timeout has specified min/max; small timing circuit | Pulsed fault is not a sustained health indication; qualification and arm race need circuit validation |
| B: Nexperia 74HC123 plus the same hardware arm logic | Inexpensive dual monostable; sustained Q-low after expiry | RC coefficient has no guaranteed worst-case bounds at 3.3V |

Neither topology is a safety-certified circuit or proof against every component failure. Both need passive default-off power stages and bench validation.
The baseline's shorted heater-switch MOSFET residual risk remains: normal heater current may not trip a fuse, and the watchdog cannot open a hard short. baseline
Do not silently add a thermal cutoff or independent redundant heater disconnect; either would require a separate baseline decision.
Power transistors, drivers, buck, suppression, isolation buffers, and timing R/C procurement are a separate verification task, not verified BOM entries here.

## Verified Manufacturer Sources

- [T1: TI TPS3431 PDF](https://www.ti.com/lit/ds/symlink/tps3431.pdf), SNVSB66A, revised October 2021: sections 5, 6.3-6.7, 7.3-7.4, 8.1-8.3.
- [N1: Nexperia 74HC/74HCT123 PDF](https://assets.nexperia.com/documents/data-sheet/74HC_HCT123.pdf?download=1), Rev. 13, 21 February 2024: tables 3, 5-7, notes [2]-[4], sections 11.1-11.2.
- [N2: Nexperia 74HC123D product page](https://www.nexperia.com/products/analog-logic-ics/logic/specialty-logic/multivibrators/74HC123D.html): ordering suffix, package, logic family, and official PDF link.
- [F1: TI SN74LVC1G74 PDF](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf), SCES794G, September 2021: sections 5, 6.3-6.7, 8.4, and orderable addendum.
- [P1: TI TPS3808 PDF](https://www.ti.com/lit/ds/symlink/tps3808.pdf), SBVS050N, August 2026: table 4-1, sections 6.5-6.6 and 7.3-7.4.

TI PDFs were downloaded and read using macOS PDFKit; pdftotext was not installed. PDF web-text fetches did not extract usable text.
Nexperia curl attempts returned HTTP 403, including the download URL; browser fetch of that URL succeeded (331157 bytes), and PDF.js extracted its pages.
TI's attempted SN74HC123 PDF URL returned 404; no TI HC123 timing data is substituted for the verified Nexperia part.
This research was delegated to a subagent. The available subagent tool waits for completion rather than running in the background; primary-source checks were performed within that delegated task.

## JLCPCB Assembly Listings

These are observed JLCPCB detail-page identities, not guessed LCSC codes. Stock and prices are lookup snapshots, not reservations. [J1]-[J4]

| Role / exact manufacturer order code | JLCPCB code | Displayed package / manufacturer package | Class and observed stock | Source |
| --- | --- | --- | --- | --- |
| TI TPS3431SDRBR | C702145 | VDFN-8-EP(3x3) / TI DRB VSON-8, 3x3mm | Extended; 0, pre-order | [J1] |
| Nexperia 74HC123D,653 | C5597 | SOIC-16 / SO16 SOT109-1 | Extended; 18501 | [J2] |
| TI SN74LVC1G74DCUR | C70285 | VSSOP-8 / DCU, 0.5mm pitch | Extended; 12196 | [J3] |
| TI TPS3808G33DBVR | C43698 | SOT-23-6 / DBV | Extended; 36040 | [J4] |

- [J1: TPS3431SDRBR / C702145](https://jlcpcb.com/partdetail/TexasInstruments-TPS3431SDRBR/C702145).
- [J2: 74HC123D,653 / C5597](https://jlcpcb.com/partdetail/Nexperia-74HC123D_653/C5597).
- [J3: SN74LVC1G74DCUR / C70285](https://jlcpcb.com/partdetail/TexasInstruments-SN74LVC1G74DCUR/C70285).
- [J4: TPS3808G33DBVR / C43698](https://jlcpcb.com/partdetail/TexasInstruments-TPS3808G33DBVR/C43698).

Exact SN74HC123DR search returned zero; broad SN74HC123 search showed other manufacturers, not a verified TI replacement. [J5](https://jlcpcb.com/parts/componentSearch?searchTxt=SN74HC123DR)
Exact TPS3808G33DBVR and broad TPS3808 searches initially returned zero; TPS3808G33 search and J4 verified the actual listing. Search absence is not proof of unavailability.
No LCSC fallback was needed. No Basic status is claimed: these four pages/search results displayed Extended. [J1]-[J4]
Observed one-piece prices were approximately $0.31 HC123, $0.30 latch, $0.44 supervisor; TPS3431 pre-order estimate approximately $3.14, minimum 3. [J1]-[J4]
Compare assembled total, including extra latches, qualification, R/C, and Extended fees, not timer unit price alone; prices/fees need rechecking at order time.

## Shared Rails, Startup, and Arm Contract

Conceptual assumption for both: a small unswitched 3.3V safety rail, `SAFE_3V3`, derived from the actuator-side 12V, with common signal ground.
This rail stays alive whenever actuator energy is available; it is not the switched servo/stepper rail and is never tied to Pi 3.3V or Pi 5V.
Monitor SAFE_3V3 and Pi 3.3V separately; both must be good to permit outputs. A Pi crash with 3.3V present must still be caught by heartbeat expiry.
An actuator-side-powered TPS3808G33 can sense Pi 3.3V; a second supervisor can sense SAFE_3V3. Use open-drain reset combining with correctly referenced pull-ups. [P1, sections 5, 7.3]
Add actuator-supply UVLO/rail-good qualification where needed; its thresholds and regulator selection are unverified, not additional adopted baseline requirements.
Do not treat TPS3431 as the brownout supervisor: its below-POR outputs are undefined, and its low-voltage prose/table contain inconsistent WDO descriptions. [T1, sections 6.5, 7.4]
TPS3808G33 nominal negative threshold is 3.07V; full-temperature +/-1.5% gives 3.02395-3.11605V; hysteresis maximum is 2.5% of threshold. [P1, table 4-1, section 6.5]
For a Pi-power monitor, the highest recovery threshold can approach 3.19265V; verify actual rail tolerance, noise, and load dips, rather than assume any 3.3V rail clears it.
TPS3808 CT-open release delay is 12-28ms (20ms typical); CT-to-VDD is 180-420ms via the specified resistor. [P1, sections 6.6, 7.3.2]
Its 0.8V POR guarantee has the explicit condition `Trise(VDD) >= 15 us/V`; RESET is undefined below POR. Fast ramps outside that condition need additional proof. [P1, sections 6.5, 7.4]
Hold the timer reset/qualification and all arm storage cleared during startup and brownout; passive output pulls must protect the interval before supervisors or logic operate.
A bare RC clear is not accepted as a reset supervisor: slow ramps, rapid off/on with retained capacitor charge, thresholds, and brownout can defeat it.
If an RC is proposed later, bound its reset-low duration, discharge path, ramp-rate envelope, and Schmitt-buffer transition rate against the actual datasheets.

Use SN74LVC1G74 hardware storage at SAFE_3V3: `D=1`, `/PRE=1`, asynchronous `/CLR`, and Q as a stored permission. Clear overrides clock while asserted. [F1, sections 5, 8.4]
Main `ARMED` latch CLK is the conditioned **raw ARM rising edge**, never `ARM AND HEALTH`; gating CLK can invent a rising edge when health recovers with ARM stuck high.
For stronger recovery discipline, add `READY` storage: cleared with ARMED on every fault; set only by a raw ARM falling edge while qualified healthy; main D is READY.
Then the hardware arm sequence is high-low-high after health qualification: first high cannot arm when READY=0; low establishes READY; final rise arms.
An ARM held high or low throughout fault/recovery cannot re-arm, even when a fault pulse ends. An ARM previously stuck high must first fall, then rise deliberately.
Use a separate `EDGE_SEEN` latch clocked by an inverted raw heartbeat falling edge, not a gated heartbeat clock; clear it on power fault and timer fault.
It prevents timer startup or reset-release artifacts from being treated as proven heartbeat. A first edge coincident with clear release may be missed; require subsequent edges.
Define `RAW_OK = rails_good AND timer_nonfault AND EDGE_SEEN`; define `QUAL_OK` as delayed-release, immediate-fault-clear qualification of RAW_OK.
A further TPS3808 MR driven from RAW_OK is one conceptual delayed-release implementation (CT open: 12-28ms); actual combiners, thresholds, and input slew need verification. [P1]
ARMED and READY clear on loss of QUAL_OK; effective `PERMIT = rails_good AND timer_nonfault AND QUAL_OK AND ARMED` also masks fault directly.
Do not tie the sticky arm fault back into timer reset: the timer must be allowed to recover while outputs stay unarmed, or the circuit can deadlock.

## Topology A: Dedicated Edge Watchdog

TPS3431 at SAFE_3V3: strap EN and SET1 high in hardware, bypass VDD, and use a pull-up on active-low open-drain WDO. Do not give software a disable bypass. [T1, sections 5, 7.3]
Factory options: CWD open yields 1360/1600/1840ms; CWD through 10kOhm to VDD yields 170/200/230ms, min/typ/max over specified supply and temperature. [T1, sections 6.5-6.6]
The resistor must remain within the specified 9-11kOhm range including tolerance and temperature drift; it selects a factory setting, not an RC time constant. [T1, section 6.3]
WDI detects **falling edges only**; minimum pulse duration is 50ns. Repeated rising edges without valid falling edges are not heartbeat service. [T1, sections 5, 6.6, 7.3.2.2]
Each timely falling edge renews the timeout; a stuck-high or stuck-low WDI expires no later than tWD(max) after the last accepted edge. [T1, figures 6-2, 7-1]
WDO asserts low for tRST=170-230ms, then releases; WDI is ignored while WDO is low. It is a pulsed fault, not a latched or sustained unhealthy signal. [T1, sections 5, 6.6, figure 6-1]
Thus WDO-high alone is not proof of recovery. Its fault clears EDGE_SEEN, READY, and ARMED; a fresh accepted heartbeat and explicit arm sequence are necessary.
During continuing failure, subsequent timeout cycles must not create permission when WDO releases; the cleared storage and EDGE_SEEN qualification enforce this logically.
Startup ignores early WDI: TI states at least 300us above 1.8V, describes tINIT=381us typically, and requires 150us after re-enabling for WDI response. [T1, sections 6.5-6.6, 7.3.2]
Do not add 381us as a guaranteed maximum: no startup maximum is specified. Outputs stay off for arbitrarily slow boot; initialization liveness is not the shutdown budget.
Conservative start sequence: supervisors release, observe timer startup/fault cycle, send multiple correctly spaced falling edges, qualify RAW_OK, then perform ARM high-low-high.
At 3.3V WDI VIH is 0.8*VDD, not the latch's 2V threshold; verify interface high level at SAFE_3V3 maximum, using a SAFE-rail buffer if needed. [T1, section 6.5; F1, section 6.3]
For comparison only, capacitor timing follows 77.4*C(nF)+55ms with +/-9.5% ideal-capacitor estimates in section 8.1.1.2; that application section is expressly not the TI component specification. [T1, section 8]
Do not present its 10nF approximately 829ms result or front-page +/-2.5% typical precision as a guaranteed factory-timeout bound.

## Topology B: Retriggerable Monostable

Use the verified Nexperia 74HC123D,653 at SAFE_3V3, not an unspecified SN74HC123 clone. HC recommended supply is 2-6V; HCT is 4.5-5.5V. [N1, table 5; J2]
Channel 1: B high, A from heartbeat, nRD from power-good reset; R from VCC to REXT/CEXT, C between CEXT and REXT/CEXT, with CEXT grounded as recommended. [N1, table 3, section 11.1]
Falling A edges trigger/retrigger Q high; stopping either high or low lets Q expire low. nRD low forces Q low; repeated valid edges extend the pulse. [N1, tables 2-3, figure 8]
Q drives timer_nonfault through suitable logic, not a wired connection to push-pull outputs; Q-low supplies a **sustained** clear until another trigger.
Heartbeat recovery can raise Q but cannot clock ARMED; EDGE_SEEN qualification and READY plus a fresh raw ARM sequence remain mandatory.
Power-on Q is **not guaranteed low**: section 11.2 explicitly warns of an RC-length output pulse and shows a reset circuit. [N1]
Even reset release can trigger Q when A low and B high, per the nRD-rising row of table 3; mask it with cleared EDGE_SEEN and arm storage, not an assumption that it never happens.
Keep channel 2 reset and inputs at defined levels when unused; do not let its pins float or invent an unverified second timing function. [N1, pin/function tables]
At 3.3V use rail-compatible conditioning; HC is CMOS-level, and the published static table's test points are 2/4.5/6V, not a full bespoke 3.3V timing guarantee. [N1, tables 5-6]
HCT at 5V has VIH>=2V and VIL<=0.8V so 3.3V source logic can be compatible, but its outputs are 5V-domain and its inputs have supply clamp diodes. [N1, tables 4-6]
Never return a 5V HCT output directly to Pi; do not power HCT at 3.3V. Any HCT alternative needs level translation and separate powered-off/backfeed checks.
For C>10nF, tW=K*R*C is explicitly **typical**: K=0.45 at 5V and 0.55 at 2V; figure 6 is a typical voltage curve, not Kmin/Kmax. [N1, table 7 note 2]
Table 7 provides no min/max pulse width for the RC example, and no guaranteed K interval over supply/temperature at 3.3V. Therefore this topology's deadline is **not closed**.
The minimum retrigger spacing depends on R/C; the note-3 expression is at 5V and is not a guaranteed 3.3V maximum retrigger-recovery bound. [N1, table 7, figure 8]
Bench characterization can reveal unsuitable behavior but cannot turn typical K or a 5V formula into a manufacturer-guaranteed worst-case limit.

## Hardware State Table and Race Boundary

These are conceptual logical states common to A and B, not a claim that an unimplemented asynchronous circuit meets every analog race constraint.

| Event / condition | Timer and qualification | READY / ARMED | Actuator permission |
| --- | --- | --- | --- |
| 12V on, Pi absent; or either monitored rail bad | Reset/qualification held low | 0 / 0 | Off, including before logic is valid |
| Boot, no genuine heartbeat; HC startup pulse or TPS WDO high | EDGE_SEEN=0, QUAL_OK=0 | 0 / 0 | Off |
| Fresh heartbeat, qualification complete, ARM static | QUAL_OK=1 | 0 / 0 | Off |
| ARM high-low-high while qualified | READY captures falling edge; ARMED captures final rise | 1 / 1 | Allowed subject to per-output interlocks |
| Heartbeat stuck high or low; timer expires | RAW_OK falls; direct fault mask disables | 0 / 0 after clear propagation | Off |
| A's WDO pulse ends without heartbeat | EDGE_SEEN=0 | 0 / 0 | Off |
| Heartbeat resumes, ARM remains high | Timer/qualification recover, no raw ARM clock | 0 / 0 | Off |
| New low-high ARM sequence after recovery | READY then ARMED set | 1 / 1 | Allowed |
| ARM rise during asserted fault | Asynchronous clear dominates | 0 / 0 | Off |

SN74LVC1G74 at 3.3V specifies clear-low width >=2.7ns, clear/preset-inactive setup >=1.2ns, D setup >=1.3ns and hold >=1.2ns. [F1, section 6.6, full-temperature column]
Its clear-release-to-clock setup is the recovery constraint; no separate removal specification is published here. Do not infer immunity to simultaneous clear/clock transitions.
The 170ms minimum TPS fault pulse greatly exceeds clear width; HC sustained fault is also sufficient until retrigger, but a near-timeout retrigger can truncate the low interval.
Stretch/qualify fault-clear release in hardware, and verify minimum low pulse at every latch after real gate delays; the 12ms qualification delay is a proposed implementation aid, not a completed proof.
Clock and clear inputs are not Schmitt inputs: F1 limits transition rate to 10ns/V at 3.3V. Condition slow RC/open-drain releases with verified logic; do not connect a slow RC directly.
At timeout, direct PERMIT masking must win regardless of ARMED transient state; subsequent clear must erase READY/ARMED before fault masking can release.
An ARM edge at the exact healthy-release aperture can violate recovery; arbitrary asynchronous races cannot be guaranteed safe by a truth table or software delay alone.
Circuit completion requires hardware clock qualification/synchronization or a proven reject interval that consumes pre-health ARM edges, plus worst-case propagation/recovery analysis; do not use AND-gated CLK.
Prototype assumption: no accepted arm until at least 100us after QUAL_OK, stable D, and a full low-high sequence; this is a test stimulus constraint, not a hardware guarantee against a faulty GPIO.
Test stuck ARM across every fault release and sweep ARM/heartbeat phase through timeout and reset release; unresolved aperture behavior blocks approval of either topology.

## Timing Budgets and Tolerance Examples

Baseline total: $T_{off,max}=T_{lease,detect,max}+T_{service,max}+T_{HW,max}+T_{gate,max}+T_{decay,max}\le2\,s$.
Start at the last accepted application-progress evidence; include lease polling phase and scheduling stalls, then the last possible service-generated heartbeat, not merely heartbeat-stop time.
Illustrative allocation only: lease detection 0.50s, service response 0.10s, gate propagation 0.01s, physical current/supply decay 0.14s; all require measured/enforced bounds.
A's 200ms factory setting gives 0.50+0.10+0.230+0.01+0.14=0.980s, leaving 1.020s unallocated. Its timer bound is specified; the complete system bound is not yet verified. [T1, section 6.6]
A's 1.6s factory setting gives 0.50+0.10+1.840+0.01+0.14=2.590s: it fails this illustrative allocation; a nominal 2s hardware timeout is also unacceptable.
Heartbeat example for A: one falling edge every 100ms, with maximum extra gap jitter 40ms, gives 140ms<170ms minimum timeout and 30ms guard.
That jitter allowance is a design assumption, not a Linux scheduling guarantee. Do not confuse toggling every 100ms with a falling edge every 100ms: symmetric toggles give a 200ms falling-edge period.
Use pulse high/low widths comfortably above 50ns, e.g. millisecond-scale service pulses; measure gaps under I/O load, broker stalls, and startup. [T1, section 6.6]
Factory A has no timing capacitor tolerance; a 10kOhm +/-1% selector with assumed +/-0.5% temperature drift stays at 9.85-10.15kOhm, inside the 9-11kOhm requirement.
B numerical illustration, **not guaranteed at 3.3V**: R=470kOhm, C=2.2uF, assumed Ktyp=0.50 gives 0.517s; no exact R/C part is selected.
Assume resistor initial +/-1% plus +/-0.5% drift, capacitor initial +/-10%, temperature +/-5%, DC-bias retention 0.80-1.00, and aging retention 0.97-1.00.
Then $R_{min/max}=R_0(0.985/1.015)$; $C_{min}=C_0(0.90)(0.95)(0.80)(0.97)$ and $C_{max}=C_0(1.10)(1.05)$.
Holding K artificially fixed at 0.50 gives Tmin approximately 0.3379s and Tmax approximately 0.6061s; the apparent total 1.3561s is **not a valid worst-case bound**.
The actual bounds require $K_{min/max}$ over rail and temperature plus leakage/parasitic effects; those are absent. A reliable jitter allowance also requires an actual guaranteed Tmin and retrigger bound. [N1, table 7]
Do not assign +/-10% to K without evidence or extrapolate K=0.45 at 5V into 3.3V. Ceramic bias loss, temperature, aging, leakage, and resistor drift need exact-component data.
Large high-K ceramic/electrolytic capacitors make long HC intervals especially uncertain; a bench histogram does not certify all units or aging corners.
For both, startup qualification delays prevent arming but do not extend the armed shutdown deadline; fault detection must bypass delayed release logic and disable immediately.

## All-Output Gating and Powered-Off Interfaces

Both timer topologies feed the same PERMIT tree; Pi requests can only further restrict it. No direct Pi-to-power-stage bypass is allowed.
- Heater: gate PWM with PERMIT and dome-measurement-validity, default gate pull-down, and suitable driver. Frozen-high PWM must lose drive; a shorted power MOSFET still defeats this path. baseline
- Fan: conceptually high-side-switch 12V so fan ground remains referenced; source-to-gate pull-up keeps a P-channel stage off without drive, with a suitably rated level-shift stage and gate clamp.
- Stepper: for the unmodified five-wire 28BYJ-48, disable every sink and interrupt the 5V common/supply where appropriate; verify flyback loops, stored supply energy, and actual coil-current decay. baseline
- Servo: interrupt local 5V power, provide bounded discharge, and force/tri-state pulses through powered-off-safe isolation; missing pulses alone do not satisfy power removal. baseline
High-side driver must not connect a 12V gate or its pull-up to GPIO: default its level-shift transistor off with a base/gate pull-down; Pi command cannot independently hold it on.
Reference pull-ups to the receiving safe logic rail, not an absent Pi rail; use input conditioning that does not feed SAFE_3V3 into an unpowered Pi pin.
Likewise isolate fan tach, servo signal, stepper control, heartbeat, and ARM against both directions of backfeed; a series resistor alone is not proof of zero actuator power.
HC123 has input clamp diodes; do not assume Ioff. LVC1G74 has specified partial-power-down Ioff up to +/-10uA at VCC=0, which does not validate the rest of an interface. [N1, tables 4, 6; F1, section 6.5]
Ensure switching-device body diodes, tach pull-ups, flyback paths, and signal clamps cannot bypass the intended off state; define permitted residual voltage/current for each actuator in the bench plan.
If safety logic instead uses Pi 3.3V, its death removes active watchdog control: acceptable only with a proven Pi-rail-loss hardware power gate and passive default-off drivers while 12V remains.
That alternative is not equivalent to an always-powered watchdog and is not selected here. Rail-loss disable time, brownout behavior, and re-arm clearing still need independent proof.

## Safe Bench Acceptance Work

Use current-limited low-voltage bench supplies only; no mains work. Fuse test branches, restrain motion, and start with dummy loads before attaching actuators.
1. Stop heartbeat separately high and low at every phase; log last application progress, final WDI edge, timer fault, PERMIT, output voltage, and actual current to check the full 2s limit.
2. Freeze autonomous heater/servo PWM while crashing or suspending the Pi service/application; progressing supervision must cease, despite continuing PWM and retained MQTT requests.
3. Restore heartbeat without ARM changes; all outputs must remain off. Repeat with ARM held high, held low, and disconnected across repeated TPS fault pulses and HC retrigger recovery.
4. Sweep ARM edges and heartbeat retriggers across timeout, reset assertion, and clear release; look for narrow unintended enables, metastability, insufficient clear width, and synthetic clock edges.
5. Sequence 12V first, Pi first, Pi 3.3V absent, Pi reboot, safety-rail collapse, brownout, fast/slow ramps, and rapid power cycling with charged timing/output capacitors; record off state before logic validity.
6. Perform the explicit hardware high-low-high arm sequence only after healthy qualification; confirm new faults erase READY and ARMED and startup artifacts cannot establish permission.
7. At -20/+60 degrees C and supply extremes, measure heartbeat jitter under CPU/storage/I2C/network load; characterize multiple HC units, R/C corners, leakage, bias, and aging uncertainty.
8. Measure heater current and fan supply-off/tach behavior; check stepper coil current with the real flyback circuit and servo supply/current with real mechanical load, including signal-induced backpower.
9. Verify motor current actually decays and servo power is removed inside the assigned decay budget; enable waveforms alone are insufficient. Fan inertia and heater thermal cooling are not electrical de-energization time.
10. Force stale/invalid dome readings while heartbeat stays healthy: heater must stop without wrongly coupling fan policy to that measurement fault. baseline

Approval blockers: concrete latch/qualifier race proof, complete power-off/backfeed schematic, enforceable lease/service bounds, measured load decay, startup ramp coverage, and B's missing guaranteed timing coefficient.
Findings favor investigating A's short factory interval for bounded timing and B for cost experiments; this is comparison, not a component selection or a change to the baseline.