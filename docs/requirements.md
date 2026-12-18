# All-Sky Camera Controller Hardware Baseline

> **Historical baseline (2026-10-02).** Later decisions changed parts of it: input protection and arming were removed (057), the mux was replaced by two I2C buses, and the fan is on/off. The current design is `hw/`, summarised in [hardware-overview.md](hardware-overview.md). The KiCad workflow contract it links was removed in the 2026-11 reorganization.


Confirmed by the user on 2026-10-02. This is a requirements baseline, not an approved schematic or production design.

## Design Data and Review Workflow

The user approved the KiCad-based design and review contract on 2026-10-02. It defines circuit-source ownership, generated schematic review artifacts, maintained routed-board ownership, repository-local dependencies, tooling qualification, and separate review/release gates. This workflow approval does not authorize controller PCB layout or change the hardware approval limits below.

## Purpose and Scope

Build a compact Raspberry Pi 5 controller board for an outdoor all-sky camera. The board connects environmental sensors, a dome heater, a ventilation fan, and optional motion actuators. It resides inside a dry enclosure.

Use Pi-controlled hardware without an onboard application microcontroller. Investigate compatibility with existing all-sky software separately before finalizing GPIO allocation and software-facing control interfaces.

Camera subsequently selected by the user: Player One Neptune-C II. The user approved indi-allsky as the primary software target, using INDI for camera capture. Pi 5 acceptance testing remains required. Include the camera's measured power demand in the system budget. Keep the controller interface adaptable to other applications; GPIO assignments remain provisional.

The user approved a single Pi-side controller service as the sole owner of sensor/mux transactions and actuator hardware. It enforces measurement validity, output gating, heartbeat supervision, and arm state. MQTT is the approved transport between indi-allsky and this service for sensor telemetry and actuator requests. Topic layout, broker deployment/security, adapters, and the application-liveness contract remain to be specified.

MQTT connectivity and retained actuator requests do not constitute heartbeat supervision or permission to arm. Preserve a separate supervision contract and explicit re-arm action; stale/replayed requests must not bypass the hardware timeout or heater measurement-validity interlock.

## Mechanical Requirements

- Fit above the PoE M.2 board using the Raspberry Pi 40-pin GPIO header.
- Minimize footprint with a narrow board along the header and two mounting holes at the nearby Raspberry Pi mounting positions.
- Use M2.5-compatible mounting holes for shared Pi standoffs, not M3 screws through the Pi.
- Place cable connections along the outer edge; use straight (vertical/top-entry) JST-PH 2.0mm connectors (user direction 2026-10-05 supersedes the earlier right-angle preference). The stepper port uses the JST-XH 2.50mm header that mates the plug fitted on the 28BYJ-48.
- Provide a conventional three-pin servo header and two solderable 2.54mm input-power header pads.
- Stack height is not constrained by the enclosure, but transformer, SSD, cooling, and cable clearances must be checked.
- Treat this as a 40-pin add-on; formal HAT/HAT+ compliance is not an approved requirement.
- Prefer inexpensive parts and assembly over the absolute smallest PCB outline.

## Power Requirements

- Receive 12V from the existing PoE M.2 board through the two input pads, usable for soldered wires or a pin header.
- Generate a local 5V actuator supply using a bare step-down IC populated directly on the PCB; target a 2A-capable converter stage for the servo and stepper only. The PoE board supplies Pi-side 5V; the local converter does not supply the Pi, camera, SSD, or watchdog logic.
- Do not connect the local 5V converter output to the Pi's 5V rail. Use a common signal reference where required.
- AP63205WU-7 is approved as the working converter candidate, not a production-qualified circuit. The verified 1A ME3116AM6G is no longer pursued for the 2A target. Supporting-component selection and compact-board thermal validation remain required.
- Include appropriate input reverse-polarity protection, overcurrent protection, and actuator transient suppression.
- Do not require heater load shedding during motion.

The likely source is the Waveshare PoE M.2 HAT+ (B). Its product page advertises 12V/2A maximum and a 25W combined 5V-plus-12V output budget. Confirm the exact source board and available system power before approving the design; rail maxima are not additive.

## Approved Power and Watchdog Architecture

- Proceed with schematic development using discrete input protection: fuse, reverse-polarity MOSFET, and TVS. Exact devices/values and protection coordination remain provisional; a TVS is not a sustained-overvoltage disconnect for the fan.
- Develop an HC123-based edge-sensitive watchdog prototype with hardware arm storage and proper startup/reset conditioning. Approximate timing is acceptable; HC123 and an RC alone do not establish safe startup or re-arm behavior.
- Supply watchdog/arm logic from a small unswitched 3.3V regulator derived from protected 12V, independent of Pi rails and switched actuator power. Exact regulator and power-off-safe interfaces remain to be selected.
- Treat system power adequacy as a bench acceptance gate, not a proven consequence of the converter's 2A rating. Test heater/fan running with Pi, camera, and SSD load during servo operation and stepper operation separately.
- Preserve no simultaneous motion and no heater load shedding. If the shared PoE budget fails, return for a user decision on supply or load requirements rather than silently changing them.
- These are working architecture approvals, not schematic, fabrication, or production approval. Do not start PCB layout as part of this decision round.

## Sensor Ports

- Two external SHT30 sensors fixed to the same I2C address.
- One external TSL2591 light sensor.
- External-air SHT30: beneath the enclosure, measuring outside temperature and humidity. Provide ventilated weather protection; direct rain exposure is not intended.
- Dome SHT30 and TSL2591: inside the dome. The SHT30 measures dome air, not dome-surface temperature.
- Approximately 15cm cables, JST-PH connectors, and 3.3V sensor power and I2C logic.
- Isolate the same-address SHT30s on two independent Pi I2C buses wired from the 40-pin header, without a multiplexer (user direction 2026-10-05): top bus for the dome SHT30 and TSL2591, bottom bus for the external-air SHT30.
- Verify actual sensor modules, pull-ups, connector pin order, protection, and bus performance before finalizing the circuits.

## Actuator Outputs

| Output | Requirement |
| --- | --- |
| Heater | 12V, 5W dome heater; PWM control; nominal current approximately 0.42A (fitted: 6 W, about 0.5 A, 2026-12-16) |
| Fan | Noctua NF-A6x25 FLX; three-pin connection; switched 12V on/off control and RPM readout |
| Focus actuator | Onboard driver for an unmodified five-wire, 5V 28BYJ-48 stepper |
| Servo | Three-pin port for JX PDI-2205MG or a compatible small RC servo |

The user replaced variable-voltage fan speed control with simple on/off control. No fan PWM or variable-voltage stage is required. Include a watchdog-controlled power-off path and verify tach signal levels, pull-ups, reference ground, pulses per revolution, and behavior with fan power off before connecting to Pi GPIO. Avoid tach-related back-powering; switching topology remains undecided.

## Heating Policy

- Use dome-air temperature and humidity/dew-point margin as the primary condensation indicator.
- Use the external-air SHT30 as weather telemetry initially, not a required heater-control input. (Changed 2026-12-16: the outside-air dew margin sets the heater demand, limited by the dome air's lift above the outside dew point; the dome's own dew margin is a second demand. Either sensor alone is enough, the fallback duty applies only when both are invalid.)
- Require fresh, valid dome temperature and humidity before permitting heating; tune duty and thresholds experimentally.
- Dome-air measurements do not prove that the dome surface is above its condensation threshold. No surface-temperature sensor is included in the baseline.

Servo and stepper motion do not operate simultaneously. Motion outputs are normally de-energized. Verify servo operating voltage and stall current; the 2A converter target does not establish compatibility with every small servo.

## Shutdown and Fault Behavior

- Use a hardware heartbeat timeout independent of actuator PWM generation.
- Detect continuing heartbeat edges: either a stuck-high or stuck-low signal must expire. Simple DC smoothing alone does not meet this requirement.
- Generate heartbeat from a progressing Pi service supervision loop, not an autonomous PWM waveform. The user relaxed exact watchdog timing: approximately 2 seconds remains a design target, not a guaranteed total shutdown deadline. Include application-liveness detection, timer tolerances, and electrical de-energization when evaluating observed shutdown time.
- At boot/reset, actuator outputs default off or de-energized.
- On loss of control, disable heater and fan, de-energize stepper coils, and remove servo power after a short watchdog timeout. Exact timing is not mandatory; shutdown must still occur reliably, and observed delays must be documented during bench validation.
- Require explicit re-arming after control returns.
- Timeout clears an arm latch; restored heartbeat alone must not re-enable outputs. Select an edge-sensitive watchdog/retriggerable timeout and hardware arm gating during circuit design.
- Missing servo pulses alone do not satisfy the servo power-off requirement.
- Invalid or stale dome temperature or humidity readings disable heating even with a healthy heartbeat.
- A temperature-data fault does not automatically force the fan off; fan control remains separate while control is healthy.

An independent external heater thermal cutoff was explicitly declined. A shorted heater-switch MOSFET can leave the heater continuously powered despite the watchdog. Ordinary overcurrent protection does not reliably clear this normal-current fault. This residual risk remains part of the baseline.

## Environment

- Target ambient operating range: -20 to +60 degrees C.
- Accepted fan exception: retain the Noctua NF-A6x25 FLX despite its published -10 degrees C minimum operating temperature. The user accepts operation below that published limit; this does not establish manufacturer qualification at -20 degrees C. Check cold startup and RPM behavior, and report fan failure rather than assuming guaranteed cold operation.
- Controller board inside a dry enclosure; direct weather or condensation exposure of the board is outside the agreed scope. External-air and dome sensor placement require separate environmental validation.
- Validate regulator and driver temperature rise at maximum intended load and ambient temperature.

## Open Validation and Design Work

- Confirm source-board identity and the combined worst-case power budget, including Pi, camera, SSD, heater, fan, and the larger motion load.
- Verify servo stall demand and usable 5V converter capacity on the compact PCB.
- Verify fan ratings, on/off startup, RPM conversion, tach electrical interface, and hard-off/back-power behavior.
- Select the buck, stepper driver, I2C isolation, watchdog, PWM sources, switching devices, and protection parts using verified datasheets and assembly listings.
- Ensure heater and servo timing can differ without incompatible shared PWM settings.
- Finalize indi-allsky transport, application supervision, sensor freshness limits, heater thresholds, and GPIO allocation against the approved single-service architecture.
- Finalize connector pin orders, exact PCB outline, mounting geometry, and stack clearances.
- Test boot/reset, application crash with PWM still running, heartbeat stuck high/low, timeout, explicit re-arming, and stale/disconnected dome temperature/humidity readings.

## References

- [Waveshare PoE M.2 HAT+ (B) product page](https://www.waveshare.com/poe-m.2-hat-plus-b.htm)
- [Waveshare wiki](https://www.waveshare.com/wiki/PoE_M.2_HAT%2B_%28B%29): published text dimensions conflict with the product page; use verified mechanical drawings for layout.
- [Noctua NF-A6x25 FLX](https://www.noctua.at/en/products/nf-a6x25-flx)
- Software compatibility research