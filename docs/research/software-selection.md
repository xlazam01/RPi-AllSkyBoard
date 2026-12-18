# All-Sky Software Selection Research

Session research date: **2026-10-02**. Research only; no software installation, target execution, or physical hardware testing.
Requirements: hardware baseline and research ticket.
**Subsequent approved changes:** one Pi-side controller service and MQTT transport are approved; the FLX fan now uses switched 12V on/off with RPM readout, not variable-voltage control. Earlier voltage-stage recommendations below are historical and superseded by the baseline. Dome temperature and humidity govern heating; external-air readings are initially telemetry. Exact adapters, MQTT topics, broker deployment/security, and supervision contract remain unspecified. Native fan on/off request semantics can be adapted, but tach acquisition and independent watchdog gating still require implementation and validation.
Vocabulary follows the existing glossary; no ADR files were present.
The baseline and glossary are unchanged; the research ticket records completion separately. No pinout, circuit, or component selection is approved here.

## Executive Recommendation

**Approved software target:** the user selected **Player One Neptune-C II** and approved **indi-allsky through INDI** as the baseline. Pi 5 acceptance testing remains required. The official INDI Player One driver explicitly lists this exact model as tested. Its source links the vendor SDK and enumerates cameras dynamically; indi-allsky registers the Player One INDI drivers. No direct native Player One camera client is present in the reviewed indi-allsky camera registry. [C1] [C2] [C3] [C4] [C5]

The manufacturer identifies Neptune-C II as a color Sony IMX464 camera with a 12-bit ADC, USB 3.0/2.0, and exposures up to 2000 seconds. Do not confuse it with the original Neptune-C. indi-allsky documents Player One RAW16 configuration; RAW16 output does not imply a 16-bit sensor ADC. The reviewed manufacturer manual does not establish a numeric maximum camera power rating for the PoE budget. [C6] [C7]

**Original family-level recommendation, now narrowed by the selected camera:** keep both applications eligible until the camera family and exact model are selected.
For a non-ZWO USB astronomy camera, investigate **indi-allsky first**: its owner documents multiple vendors and its controlling camera client uses INDI exposure/BLOB interfaces. Allsky's reviewed native camera implementations are Raspberry Pi and ZWO paths. This is an integration-fit judgment, not a claim that every INDI camera works. [A1] [A2] [I1] [I2]
For a listed Pi CSI camera or supported ZWO model, evaluate **both** on actual night captures and preferred workflow. Both document these families; indi-allsky prefers RAW/FITS/DNG, while Allsky offers configurable post-capture and periodic module flows. [A1] [A3] [I1] [I3]
Do not choose Allsky merely because CSI is selected, or indi-allsky merely because GPIO is needed: both now have relevant native hardware paths. [A4] [A5] [A6] [I4] [I5] [I6]

**Recommendation:** retain a separate Pi-side controller service as sole GPIO/mux owner for either application.
The required same-address isolation, FLX variable-voltage mapping, servo power cut, independent hardware timeout, explicit re-arm, and trustworthy freshness policy are not established as a complete native contract in the reviewed paths. Native heater/fan/focuser facilities are reusable behavior, not proof of this controller board's compliance. [A4] [A5] [A6] [I4] [I5] [I6] [I7]
This preserves the no-application-microcontroller baseline; exact watchdog, PWM, switching, and bus-isolation parts remain separate hardware design work.

## Evidence Boundaries

- **Verified** means directly documented by the owner or visible in the pinned source, not bench-tested here.
- **Inference/recommendation** means a proposed design or compatibility conclusion derived from cited paths.
- **Unknown/not established** means the reviewed paths do not prove it; it is not a universal assertion of absence.
- **Native/configurable** includes a project's official installable modules; **custom adapter** requires project-specific integration code.
- GitHub commit dates below are retrieved committer timestamps, not dates inferred from the session date. HEAD source is not necessarily identical to a stable package.

| Reviewed Repository | Exact SHA | Retrieved Committer Timestamp (UTC) | Snapshot |
| --- | --- | --- | --- |
| AllskyTeam/allsky | `e48292e1eecc636b2ae50afedbfc5a8676d8f063` | `2026-10-01T21:15:55Z` | [commit][AS] |
| aaronwmorris/indi-allsky | `76f036ee248ddbf81b337ba32114b82f8f8662df` | `2026-10-01T15:44:13Z` | [commit][IS] |
| AllskyTeam/allsky-modules | `30103752cb2660bc3e3e3cbffddf950698d29ccb` | `2026-10-01T18:53:45Z` | [commit][MS] |
| Adafruit/Adafruit_CircuitPython_SHT31D | `5f83ab964bb59ca85177cb771fa3a3ed56f4b420` | `2026-04-23T18:53:24Z` | [commit][DS] |
| Sensirion/embedded-i2c-sht3x | `4026a907aa9045ffc2a2813302e8ee5e69c96846` | `2026-09-29T11:25:53Z` | [commit][SS] |

Allsky's extra-module installer derives its repository from configured environment variables; hardware module claims therefore use the separately pinned official module repository, not just the core README. Installed module versions still need recording. [A7]
Maintenance evidence: GitHub reports Allsky release `v2026.10.01` published `2026-10-01T20:14:33Z`, and indi-allsky release `indi_v2026.09.01` published `2026-09-14T04:11:35Z`. Together with the commits above this establishes recent activity, not comparative reliability, popularity, or field maturity. [AR] [IR]

## Installation and Capture

**Verified, Allsky:** README lists Pi 5 and Raspberry Pi OS, explicitly excludes Ubuntu, and recommends Bookworm 64-bit Desktop. It says "Pixie", but the controlling installer accepts `bullseye bookworm trixie`; do not interpret the typo as a fourth supported OS. [A1] [A8]
The installer builds native code and installs OpenCV, USB, and lgpio development dependencies; its Python dependency selection varies with OS and bitness. [A9]
Its CSI implementation constructs an external capture command with exposure-related timeout and image output options; its ZWO implementation calls ASI exposure/data APIs. [A2] [A10]
Day/night image flows run after capture, whereas periodic modules run independently. **Inference:** periodic sensor work is useful, but a healthy periodic flow alone cannot prove capture supervision remains alive. [A3]

**Verified, indi-allsky:** current README recommends Pi 5 with 64-bit Raspberry Pi OS Bookworm or Trixie and native `.deb` installation through the official APT repository; manual source installation remains documented. Its README and sensor-worker implementation establish Python workers, image processing, database, and web components. [I1] [I20]
Its native libcamera client selects `rpicam-still`, falls back to `libcamera-still`, launches a subprocess, then processes metadata and queues the image. The INDI client exposes exposure and BLOB acquisition paths. [I2] [I3]
The README's older "only Bullseye / Pi 3 & 4" libcamera paragraph conflicts with current platform guidance, the rpicam source, and versioned Pi 5 tuning-file documentation. Treat that paragraph as inconsistent evidence, not a reason to dismiss Pi 5 CSI support or guarantee every CSI module. [I1] [I3] [I8]
Raspberry Pi documents `rpicam-*` naming from Bookworm onward, supported sensors, DNG capture, and Pi 5-specific tuning locations. Camera-specific overlay, exposure, and RAW handling remain acceptance checks. [P1]

## Feature Matrix

Each row cites the owning documentation/source. "Adapter" is a recommendation, not an already implemented integration.

| Requirement | Allsky at Reviewed Snapshots | indi-allsky at Reviewed Snapshot | Consequence / Evidence |
| --- | --- | --- | --- |
| Pi 5 OS/runtime | Native documented Pi 5; OS wording conflict resolved by installer | Native documented arm64 Bookworm/Trixie, APT or manual route | Freeze OS, application and module versions; no Pi test performed. [A1] [A8] [I1] |
| Pi CSI camera | Configurable listed models, CSI capture implementation | Configurable libcamera/rpicam client and listed models | Exact sensor/module/overlay is a decision gate. [A1] [A10] [I1] [I3] [I8] |
| USB astronomy camera | Native ZWO ASI path; README has model/date limitations | Native INDI camera path; owner lists multiple vendors | Driver/SDK/model match must precede selection. [A1] [A2] [I1] [I2] |
| SHT30 temperature/RH | Native module labeled SHT31, using Adafruit SHT31D | Native SHT3x class using the same library | Protocol applicability supported below; exact SHT30 modules untested. [A11] [I4] [S1] [S2] [S3] |
| Two fixed same-address SHT30s behind mux | Multiple sensor settings, but constructor uses root `board.I2C()` | Multiple sensor slots, but SHT3x constructor uses root `board.I2C()` | Native channel selection not established in these constructors; custom mux owner/adapter. [A11] [I4] [I7] |
| TSL2591 acquisition | Native Light Meter module; lux/IR/visible, gain/integration settings | Native class; lux/visible/IR/full spectrum and day/night settings | Data capability verified; same shared-bus ownership constraint applies. [A12] [I9] |
| Sensor data in application | JSON URL import to Allsky extra data; module/overlay flows | MQTT float input to user sensor slots | Verified telemetry routes, not freshness-safe heater APIs. [A3] [A13] [I10] |
| Heater on/off and variable duty | Configurable auto on/off, auto PWM and manual modes; API-backed GPIO/PWM | Native standard on/off, PWM and software PWM drivers; threshold levels | Both have genuine variable-duty paths, not just relays. [A4] [A14] [I5] [I11] [I12] |
| Fan native semantics | Temperature threshold or temperature-to-duty PWM; model map includes `5B` | Day/night enable, optional thresholds; standard/PWM/MQTT variants | PWM percentage is not native regulated FLX voltage control. [A5] [A15] [I6] [I13] |
| FLX variable supply voltage and hard off | Voltage mapping not established in reviewed fan path | Voltage mapping not established in reviewed fan path | Adapter plus appropriate hardware voltage stage and independent off path; baseline unchanged. [A15] [I6] [I13] |
| Pi 5 GPIO | Server prefers lgpio, then RPi.GPIO; motor path uses Blinka digitalio | PWMOut/Blinka, gpiozero and RPi.GPIO variants coexist | Inspect actual selected backend/packages; neither an import nor README proves timing. [A6] [A16] [A17] [I5] [I11] [I14] [P2] |
| 28BYJ-48 direct coils | Configured `uln2003` selects four-output sequence | Native four-output 28BYJ sequence, normal move ends all-low | Relevant unmodified-motor interface, not A4988 step/direction equivalence. [A6] [I15] [I16] |
| External INDI focuser | Not established by reviewed native motor service | INDI camera support alone does not prove external focuser support | External driver/protocol and app UI integration need separate proof; direct GPIO paths already exist. [A6] [I2] [I15] [I16] |
| RC servo pulses and power removal | Complete native servo safety path not established in GPIO/motor paths | Complete native servo safety path not established in actuator/focuser paths | Custom timing/control adapter and switched servo rail required by baseline. [A6] [A18] [I5] [I15] |
| Invalid/stale temperature disables heater | Configurable `None` fault action defaults off; keep-last/minimum-heat also exist | Read-error logging leaves previous shared-slot values | End-to-end finite-value/freshness interlock needs custom supervisor; do not presume native safety. [A19] [I7] [I10] |
| Independent heartbeat, <=2 s cutoff, explicit re-arm | Complete contract not established in reviewed GPIO/heater/motor paths | Complete contract not established in reviewed sensor/PWM/focuser paths | Custom software supervision plus independent hardware global disable; PWM is not heartbeat. [A14] [A18] [A19] [I7] [I11] [I15] |

## Sensor and Heater Findings

**Verified:** both applications construct `adafruit_sht31d.SHT31D` with an I2C address; neither reviewed constructor accepts a mux channel object. Allsky exposes multiple sensor configurations and indi-allsky allocates multiple sensors, but that does not isolate identical addresses. [A11] [I4] [I7]
**SHT30 applicability, source-backed inference:** Sensirion's own shared driver explicitly lists SHT30 and SHT31 at `0x44/0x45`, with examples using SHT30. Its high-repeatability single-shot command is `0x2400`; the Adafruit library uses the same command and validates reading CRCs. This supports reuse of the common digital protocol, not a claim that Adafruit certifies every SHT30 breakout. [S1] [S2] [S3]
The application libraries are not completely version-pinned by the reviewed GPIO requirements; record resolved dependency versions before claiming the deployed behavior matches this research. [I14] [A9]
The SHT3x internal humidity-sensor heater is distinct from the 12 V dome heater. Both sensor paths can enable that internal heater; leave its measurement effects for validation rather than treating it as dome-heater control. [A11] [I4]

**Verified:** Allsky's heater module calculates dew-margin PWM and calls the core GPIO HTTP helper; that helper fixes frequency at 1000 Hz. This is a real variable-duty path. [A4] [A14]
Its automatic decision branch checks missing temperature/dew point and supports off, keep-last, or minimum heat. `None` handling alone does not prove finite-number checking or end-to-end stale-sample rejection, including manual modes. Native fault policy must not override the baseline's unconditional invalid/stale heater interlock. [A19]
indi-allsky's sensor worker runs on a 15-second schedule, updates shared slots on success, and logs read errors without clearing those slots in that branch. Threshold decisions then use slot values and configured output levels. Therefore these paths do not establish the required freshness shutoff. [I7] [I20]
Its MQTT input converts payloads to floats, returns cached data from `update()`, and logs disconnects; a newly read cache is not evidence of a newly measured temperature. [I10]

**Recommendation:** the controller service owns channel select + sensor transaction as one serialized operation, with only one same-address sensor exposed at a time.
Do not run root-bus native sensor modules, device-manager scans, or another mux-switching process concurrently with this owner. Route TSL2591 access through it too, even if that device ultimately sits upstream of the mux.
This is an ownership proposal motivated by direct root-bus constructors; a native kernel mux/channel-bus alternative was not established in the reviewed application configuration. [A11] [A12] [I4] [I9]
Publish separate sensor identities, temperature/RH/lux, sample timestamps, validity and fault state; retain raw values and distinguish presentation-unit conversions from control units. Never infer freshness from broker receipt of a retained value. [I4] [I10]

## GPIO, Fan, and Motion Consequences

**Verified:** Allsky's server factory tries lgpio first, but the backend opens the first accessible gpiochip among 0-7, without proving that chip is the intended header controller. PWM uses `lgpio.tx_pwm`; focuser outputs instead use Blinka `digitalio`. Verify both paths, chip identity, access permissions, and line ownership on the actual Pi 5 OS. [A16] [A17] [A6]
The Allsky installer comments intend to remove RPi.GPIO on Pi 5, but its reviewed conditional assigns `PI_MODEL="0"` when model text is nonempty and checks the model in the other branch. This does not establish successful Pi 5 package replacement. Treat it as an installation evidence gap requiring inspection, not a tested failure. [A20]
**Verified:** indi-allsky has explicit gpiozero software-PWM and RPi.GPIO-importing variants, while its general PWM driver delegates to `pwmio.PWMOut`. GPIO requirements include Blinka, gpiozero and gpiod, with `rpi-lgpio` commented out. Its owner documents a Pi 5 RPi.GPIO replacement workaround. Backend behavior depends on actual installed packages, selected class and environment. [I11] [I5] [I14] [I17]
GPIO Zero's owner states only its lgpio factory supports Pi 5, with `GPIOZERO_PIN_FACTORY` available to override selection; its legacy RPi.GPIO/pigpio factories are marked not Pi 5. **Recommendation:** explicitly verify an lgpio-based deployment, not an assumed legacy pigpiod solution. This does not govern separate Blinka paths. [P2]

**Baseline constraint:** the NF-A6x25 FLX is specified here as three-pin, variable-voltage controlled, with a separate hard-off path. Native fan PWM must not silently change that requirement to supply chopping or a four-wire fan.
The reviewed Allsky module turns temperature into duty; indi-allsky's PWM driver similarly sets a duty value, not fan supply volts. Neither proves the FLX voltage transfer, startup behavior, minimum usable speed, or off leakage. [A15] [I13]
**Recommendation:** map a normalized requested fan level to a validated voltage-producing stage; make zero mean hard off and define startup behavior separately. The speed-producing stage and power-off mechanism must both respect global enable. Exact parts and usable voltage range remain undecided.
Noctua's fetched product page returned only a consent shell; this report therefore relies on the local baseline for the FLX interface and does not invent fresh manufacturer electrical ratings. [N1]

**Verified:** Allsky dispatch reads configured focuser type, including `uln2003`, and uses four outputs; normal sequence completion sets outputs false. indi-allsky's 28BYJ driver uses four `DigitalInOut` objects and resets them before/after a move; the owner explicitly documents a ULN2003-style four-input interface. [A6] [A21] [I15] [I16]
**Inference:** these are substantially closer to the unmodified five-wire motor than A4988 step/direction or a generic external INDI focuser. Onboard driver polarity, coil order, gear variant, current and de-energization on interrupted motion still need proof; GPIO pins are commands to the power driver, not coil supplies.
**Recommendation:** adapt focus UI requests into the controller service; disable native direct pin access when that service is owner. Preserve servo/stepper mutual exclusion, normally de-energized motion and the baseline's no heater-load-shedding requirement.
Servo pulse timing and supply switching are separate functions: loss of pulses is not proof of removed power. The required servo rail cut must work while any PWM generator continues running. Exact pulse range, voltage, stall demand and loaded jitter remain unverified.

## Integration and Loss of Control

All items in this section are **recommended architecture**, not native promises or approved circuitry.

1. One controller service exclusively owns mux, sensor transactions, heater/fan outputs, motion timing, heartbeat and arm state. Camera applications submit bounded requests and consume telemetry; prohibit a second GPIO/mux owner.
2. For Allsky telemetry, the verified JSON import module GETs a URL, decodes JSON, creates `AS_`-prefixed top-level variables and saves extra data. Use a local endpoint for display; a custom module/hook is still needed for control requests and supervision. Import/overlay success is not safety supervision. [A13]
3. For indi-allsky telemetry, use the verified MQTT sensor float topics and assign user slots. Native MQTT heater/fan output variants publish JSON `{"state": percentage}` with `retain=True`; their worker avoids unchanged output writes. These are request channels, not continuously fresh leases. [I10] [I18] [I19] [I21]
4. Add a distinct freshness/lease adapter that proves the capture application's supervising loop is responsive. A live PID, running service, broker connection, last image, independent periodic module or unchanged duty command is insufficient.
5. The controller service emits hardware heartbeat edges only while that supervision lease is fresh and its own control loop is making progress. Never unconditionally kick hardware from a timer when capture/supervision is dead. Do not derive heartbeat from heater PWM, servo pulses, or an autonomous repeating waveform.
6. Separate application liveness from frame cadence: long exposures need continuing supervision progress and bounded exposure-completion expectations. Capture death/stall must expire the lease; the adapter mechanism and acceptable progress states still need a prototype.
7. Hardware global enable must gate heater and fan power, stepper coil energization and servo supply independently of software output requests. Boot/reset and timeout default disabled; design the complete loss-of-control detection + gating delay to meet the baseline's **2 seconds**, including tolerances and lease delay, not just a nominal watchdog period.
8. Timeout clears arm state; restoring heartbeat alone cannot enable outputs. Require an explicit new arm action after healthy supervision and safe output initialization. Reject replayed/retained commands using session identity or sequence/expiry checks.
9. A separate heater-only interlock rejects missing, stale, non-finite, implausible or failed temperature samples before applying duty, even with healthy heartbeat. Sensor failure does not automatically disable the fan while control remains healthy. Set freshness limits from actual sampling policy; the 2-second global cutoff is not itself the sensor-age limit.

**Safety boundary from the baseline:** an independent heater thermal cutoff was declined. A shorted heater-switch MOSFET can leave normal-current heating active despite watchdog commands; ordinary overcurrent protection need not clear that fault. Neither this architecture nor a software watchdog establishes hardware safety compliance or eliminates that accepted residual risk.
Global gating and servo power removal are functional requirements, not an assertion that unspecified switches safely interrupt every fault. Review signal back-power paths when the servo supply is off; no exact parts are selected here.

## Open Evidence Gaps

- Camera is now Player One Neptune-C II and indi-allsky is approved; lens/focus mechanism, deployed driver/SDK version and desired night exposure/RAW workflow remain undecided. Model-specific INDI evidence supports the application choice, not a tested deployment. [C1] [C3] [C6] [C7]
- Native two-same-address mux channel configuration was not established in the reviewed constructors; confirm chosen isolation topology and any proposed channel-bus adapter. [A11] [I4]
- SHT30 common-command applicability is evidenced, but actual module identity, CRC/error behavior and dual-sensor operation are untested. [S1] [S2] [S3]
- Pi 5 lgpio/gpiozero/Blinka resolution, gpiochip identity, service permissions and loaded PWM/servo timing are unverified. Installer comments and library names are insufficient. [A17] [A20] [I14] [I17] [P2]
- Neither reviewed path proves the full independent timeout/re-arm/freshness contract. Allsky extra-data expiry behavior through every control mode, and indi-allsky cache freshness, require explicit acceptance tests. [A19] [I7] [I10]
- Native focus paths do not prove end-stop protection, calibration, crash-time coil release, or compatibility with the exact onboard driver; external INDI focuser integration is not established by camera support. [A6] [I2] [I15]
- No native end-to-end servo power-cut integration or FLX voltage controller was established; no electrical ratings or parts costs/availability are claimed.
- Official docs contain inconsistencies noted above; resolved installed versions may differ from reviewed HEADs. No continuous-runtime comparison or hardware maturity ranking was performed. [A1] [A8] [I1] [AR] [IR]

## Concrete Next Checks

1. With indi-allsky approved for Player One Neptune-C II, verify the actual camera enumerates through `indi_playerone_ccd`, RAW16/Bayer output, intended night exposures, USB bandwidth, restart/reconnect recovery, and measured power consumption. The INDI driver's documented bandwidth/broken-frame limitations make these acceptance checks important. Lens/focus arrangement remains to be specified. [C1] [C2] [C3] [C7]
2. On a separate Pi 5 test system, freeze a supported 64-bit OS, application release, modules and resolved dependencies; record gpiochip/backend and permissions. Compare HEAD findings against that release rather than silently installing rolling source.
3. Capture representative day/night sequences with intended exposure, resolution and processing; measure completion, image quality and recovery from camera disconnect/hang. Test only one camera owner at a time.
4. Prototype the single-owner mux adapter: alternate both SHT30s, read TSL2591, validate identity/CRC/fault reports, and prove no competing scan/channel switch can corrupt ownership.
5. Demonstrate telemetry separately from control: Allsky local JSON/extra-data mapping or indi-allsky MQTT slots; test stale cache, retained messages, unit conversions, broker restart and sample validity.
6. Prototype supervision leases during long exposures and stalled capture; prove hardware heartbeat stops when application supervision stops even if PWM, broker, web UI or controller process remains alive.
7. Bench-test boot/reset, killed/stopped application, killed/stalled controller loop, stuck PWM, heartbeat loss and re-arm. Measure all actuator shutdown paths within 2 seconds; verify servo rail physically loses power and coils de-energize.
8. With a healthy heartbeat, disconnect/stale/invalid each heater-control sensor and prove heater off while independent fan control remains available. Test recovery does not bypass explicit arm policy after global faults.
9. Validate FLX voltage/startup/hard-off behavior, servo loaded timing/stall demand, stepper coil order/interrupted motion, and mutual exclusion; only then propose GPIO allocation and approve hardware interface changes explicitly.

## Primary Source Ledger

## Focused indi-allsky Hardware Check

Rechecked against the pinned indi-allsky source above after user approval. These are configuration proposals and source findings, not installed settings or measured hardware behavior.

| Device | Native Interface | Fit to Our Baseline |
| --- | --- | --- |
| SHT30 x2 | `blinka_temp_sensor_sht3x_i2c` / `TempSensorSht3x_I2C` | Family protocol supported; native constructor uses `board.I2C()`, so same-address mux channels need custom construction. [I4] [S1] [H1] |
| TSL2591 | `blinka_light_sensor_tsl2591_i2c` / `LightSensorTsl2591_I2C` | Native if on the default upstream bus; custom bus construction if behind a mux. [I9] [H1] |
| Dome heater | `blinka_dew_heater_pwm` / `DewHeaterPwm` | Integer 0-100% duty supported; needs the MOSFET stage, hardware disable, and stale/invalid-data interlock. [I5] [I7] |
| FLX fan | `blinka_fan_pwm` / `FanPwm` | Percentage requests supported, not regulated voltage; adapt to a voltage-producing stage with independent hard off. [I13] |

**Sensor capacity:** six device configurations A-F and user slots 10-59 are available. Proposed native allocation: SHT A at 10-12 (temperature, RH, dew point), SHT B at 20-22, TSL2591 at 30-35 (lux, visible, IR, full spectrum, SQM, raw magnitude). This uses 12 measurement slots. Addresses stay equal for the SHTs; their actual fixed address still needs verification. [H2] [I4] [I9]

**Mux integration:** there is no native bus-number or channel setting in these constructors. A custom sensor can inject a channel object into the underlying SHT31D library, or open a kernel mux adapter using ExtendedI2C. Kernel channel numbering must be discovered or stabilized; do not mix kernel mux ownership with manual channel writes. This is an integration option, not a selected mux topology. [I4] [I9] [H3] [H4] [H5] [H6]

**Measurement settings:** keep `TEMP_SENSOR.SHT3X_HEATER_DAY` and `SHT3X_HEATER_NIGHT` false initially: they heat the sensing element, not the dome. TSL2591 has day/night gain and integration settings; keep `TSL2591_DISABLE_DAY=false` at the reviewed snapshot, where the disable branch returns zeros without a day/night condition. Gain/integration must be calibrated to the installation. [I4] [H7]

**Heater settings:** select `DEW_HEATER.TEMP_USER_VAR_SLOT` and `DEWPOINT_USER_VAR_SLOT` explicitly. Both SHT updates can overwrite the shared dew-point slot, so do not rely on that shared value. Establish whether each sensor measures reference air, dome-region air, or something else before assigning control roles; a humidity sensor is not automatically a dome-surface thermometer. Native threshold control compares temperature minus target/dew point and selects configured levels. Its source does not establish sample-age/finite-value protection, and failed reads can leave old values in slots. [I7] [H8]

**Timing:** native Blinka heater/fan classes pass configured PWM frequency to `PWMOut`; gpiozero/RPi.GPIO heater software-PWM variants instead use a hard-coded 100Hz. Backend availability, polarity, actual waveform and Pi 5 timing still require validation; no frequency or GPIO allocation is approved here. [I5] [I11] [I13] [I14]

**Recommended complete integration:** one controller service owns the mux, measurements and actuator hardware. indi-allsky exchanges sensor telemetry and requested output levels with it. The existing MQTT interfaces reduce application patching, but do not themselves satisfy the safety contract. This recommendation still needs architecture approval.

- Native `mqtt_dew_heater_pwm` and `mqtt_fan_pwm` use `PIN_1` as the topic and publish retained JSON such as `{"state":33}`. Unchanged outputs are suppressed, so these messages are not heartbeat leases. Use a distinct application supervision mechanism, reject replay/retained re-arming, and enforce the overall 2-second cutoff independently of PWM. [I18] [I19] [I21]
- Native `mqtt_broker_sensor` takes comma-separated topics in `PIN_1` and parses each payload as float text, not JSON. Each instance reserves ten slots: bases 10, 20 and 30 therefore occupy 10-39. This differs from the 12 useful native measurement values. [H9]
- Native MQTT sensor caches do not supply sample freshness or atomic snapshots. The controller must check its own measurement timestamps/validity and reject unsafe heater requests; broker connectivity does not prove capture supervision. [I10]

**Minimal alternative:** bus-aware sensor subclasses and output adapters inside indi-allsky reduce infrastructure, but couple integration to application internals and still need independent fault supervision. UI sensor choices and registry entries need updating for custom classes. Neither option changes the approved hardware or proves shutdown timing. [H1] [H10]

## Source References

All code links below are immutable snapshots with line anchors. Live owner documentation and release records are labeled separately; unavailable PDF/consent content was not used to establish electrical claims.

[AS]: https://github.com/AllskyTeam/allsky/commit/e48292e1eecc636b2ae50afedbfc5a8676d8f063
[IS]: https://github.com/aaronwmorris/indi-allsky/commit/76f036ee248ddbf81b337ba32114b82f8f8662df
[MS]: https://github.com/AllskyTeam/allsky-modules/commit/30103752cb2660bc3e3e3cbffddf950698d29ccb
[DS]: https://github.com/adafruit/Adafruit_CircuitPython_SHT31D/commit/5f83ab964bb59ca85177cb771fa3a3ed56f4b420
[SS]: https://github.com/Sensirion/embedded-i2c-sht3x/commit/4026a907aa9045ffc2a2813302e8ee5e69c96846
[AR]: https://github.com/AllskyTeam/allsky/releases/tag/v2026.10.01
[IR]: https://github.com/aaronwmorris/indi-allsky/releases/tag/indi_v2026.09.01
[A1]: https://github.com/AllskyTeam/allsky/blob/e48292e1eecc636b2ae50afedbfc5a8676d8f063/README.md#L166
[A2]: https://github.com/AllskyTeam/allsky/blob/e48292e1eecc636b2ae50afedbfc5a8676d8f063/src/capture_ZWO.cpp#L444
[A3]: https://github.com/AllskyTeam/allsky/blob/e48292e1eecc636b2ae50afedbfc5a8676d8f063/README.md#L263
[A4]: https://github.com/AllskyTeam/allsky/blob/e48292e1eecc636b2ae50afedbfc5a8676d8f063/docs/source/allsky_modules/extra/dew_heater.md#L163
[A5]: https://github.com/AllskyTeam/allsky/blob/e48292e1eecc636b2ae50afedbfc5a8676d8f063/docs/source/allsky_modules/extra/fans.md#L1
[A6]: https://github.com/AllskyTeam/allsky/blob/e48292e1eecc636b2ae50afedbfc5a8676d8f063/server/services/motor.py#L9
[A7]: https://github.com/AllskyTeam/allsky/blob/e48292e1eecc636b2ae50afedbfc5a8676d8f063/scripts/modules/allskymodulemanager/moduleinstaller.py#L77
[A8]: https://github.com/AllskyTeam/allsky/blob/e48292e1eecc636b2ae50afedbfc5a8676d8f063/install.sh#L3123
[A9]: https://github.com/AllskyTeam/allsky/blob/e48292e1eecc636b2ae50afedbfc5a8676d8f063/install.sh#L1598
[A10]: https://github.com/AllskyTeam/allsky/blob/e48292e1eecc636b2ae50afedbfc5a8676d8f063/src/capture_RPi.cpp#L102
[A11]: https://github.com/AllskyTeam/allsky-modules/blob/30103752cb2660bc3e3e3cbffddf950698d29ccb/allsky_temp/allsky_temp.py#L3108
[A12]: https://github.com/AllskyTeam/allsky-modules/blob/30103752cb2660bc3e3e3cbffddf950698d29ccb/allsky_light/allsky_light.py#L285
[A13]: https://github.com/AllskyTeam/allsky-modules/blob/30103752cb2660bc3e3e3cbffddf950698d29ccb/allsky_jsonimport/allsky_jsonimport.py#L77
[A14]: https://github.com/AllskyTeam/allsky/blob/e48292e1eecc636b2ae50afedbfc5a8676d8f063/scripts/modules/allsky_shared.py#L3909
[A15]: https://github.com/AllskyTeam/allsky-modules/blob/30103752cb2660bc3e3e3cbffddf950698d29ccb/allsky_fans/allsky_fans.py#L687
[A16]: https://github.com/AllskyTeam/allsky/blob/e48292e1eecc636b2ae50afedbfc5a8676d8f063/server/modules/gpio/backends/__init__.py#L6
[A17]: https://github.com/AllskyTeam/allsky/blob/e48292e1eecc636b2ae50afedbfc5a8676d8f063/server/modules/gpio/backends/lgpio_backend.py#L11
[A18]: https://github.com/AllskyTeam/allsky/blob/e48292e1eecc636b2ae50afedbfc5a8676d8f063/server/modules/gpio/__init__.py#L249
[A19]: https://github.com/AllskyTeam/allsky-modules/blob/30103752cb2660bc3e3e3cbffddf950698d29ccb/allsky_dewheater/allsky_dewheater.py#L1587
[A20]: https://github.com/AllskyTeam/allsky/blob/e48292e1eecc636b2ae50afedbfc5a8676d8f063/install.sh#L3022
[A21]: https://github.com/AllskyTeam/allsky/blob/e48292e1eecc636b2ae50afedbfc5a8676d8f063/server/services/motor.py#L230
[I1]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/README.md#L122
[I2]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/camera/indi.py#L367
[I3]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/camera/libcamera.py#L60
[I4]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/devices/sensors/tempSensorSht3x.py#L126
[I5]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/devices/dew_heaters/dewHeaterPwm.py#L12
[I6]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/docs/wiki/Fan-Control.md#L1
[I7]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/sensor.py#L674
[I8]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/docs/wiki/libcamera-enablement.md#L1
[I9]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/devices/sensors/lightSensorTsl2591.py#L114
[I10]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/devices/sensors/mqttBrokerSensor.py#L150
[I11]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/devices/dew_heaters/dewHeaterSoftwarePwm.py#L12
[I12]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/docs/wiki/Dew-Heater-Support.md#L1
[I13]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/devices/fans/fanPwm.py#L12
[I14]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/requirements/requirements_gpio.txt#L1
[I15]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/devices/focusers/focuser_28byj.py#L12
[I16]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/docs/wiki/Focuser-Device.md#L1
[I17]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/docs/wiki/Sensors.md#L1
[I18]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/devices/fans/fanMqtt.py#L196
[I19]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/devices/dew_heaters/dewHeaterMqtt.py#L180
[I20]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/sensor.py#L56
[I21]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/sensor.py#L342
[S1]: https://github.com/Sensirion/embedded-i2c-sht3x/blob/4026a907aa9045ffc2a2813302e8ee5e69c96846/README.md#L16
[S2]: https://github.com/Sensirion/embedded-i2c-sht3x/blob/4026a907aa9045ffc2a2813302e8ee5e69c96846/sht3x_i2c.c#L257
[S3]: https://github.com/adafruit/Adafruit_CircuitPython_SHT31D/blob/5f83ab964bb59ca85177cb771fa3a3ed56f4b420/adafruit_sht31d.py#L90
[P1]: https://www.raspberrypi.com/documentation/computers/camera_software.html
[P2]: https://gpiozero.readthedocs.io/en/stable/api_pins.html#changing-the-pin-factory
[N1]: https://www.noctua.at/en/nf-a6x25-flx/specification
[C1]: https://github.com/indilib/indi-3rdparty/blob/9d8aff3711efa824137123b007b97978aeac2688/indi-playerone/README.md#L1
[C2]: https://github.com/indilib/indi-3rdparty/blob/9d8aff3711efa824137123b007b97978aeac2688/indi-playerone/CMakeLists.txt#L28
[C3]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/constants.py#L452
[C4]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/camera/__init__.py
[C5]: https://github.com/indilib/indi-3rdparty/blob/9d8aff3711efa824137123b007b97978aeac2688/indi-playerone/playerone_ccd_hotplug_handler.cpp#L49
[C6]: https://player-one-astronomy.com/download/Product%20specification%20manual/Neptune-C%20II%20camera%20Manual.pdf
[C7]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/docs/wiki/INDI-custom-config.md#L130
[H1]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/devices/sensors/__init__.py#L24
[H2]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/docs/wiki/Sensors.md#L54
[H3]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/docs/wiki/Sensors.md#L122
[H4]: https://docs.kernel.org/6.12/i2c/i2c-sysfs.html#logical-i2c-bus
[H5]: https://pypi.org/project/adafruit-extended-bus/1.0.2/
[H6]: https://github.com/adafruit/Adafruit_CircuitPython_SHT31D/blob/5f83ab964bb59ca85177cb771fa3a3ed56f4b420/adafruit_sht31d.py#L185
[H7]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/devices/sensors/lightSensorTsl2591.py#L15
[H8]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/devices/sensors/tempSensorSht3x.py#L62
[H9]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/devices/sensors/mqttBrokerSensor.py#L74
[H10]: https://github.com/aaronwmorris/indi-allsky/blob/76f036ee248ddbf81b337ba32114b82f8f8662df/indi_allsky/flask/forms.py#L4183

