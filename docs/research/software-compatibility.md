# Investigate Existing All-Sky Software Compatibility

Type: research
Status: ready-for-human

## Question

Which Pi-side interfaces and available drivers best support the confirmed controller hardware while maximizing compatibility with existing all-sky software?

The investigation is complete; the user selected Player One Neptune-C II and approved indi-allsky through INDI as the primary software target. Integration architecture approval and hardware/runtime acceptance testing remain pending.

## Scope

- Examine AllskyTeam/allsky and indi-allsky against their current documentation and source; identify other relevant integrations only when evidence warrants it.
- Check support for two same-address SHT30 sensors behind I2C isolation and a TSL2591.
- Check heater PWM, variable-voltage fan control interfaces, servo pulse generation, and 28BYJ-48 focusing drivers.
- Identify GPIO, bus, timing, permissions, and external-service expectations.
- Determine how an application or supervising service can provide a control heartbeat, reject stale heater-control measurements, and explicitly re-arm outputs.
- Distinguish native support, configurable support, adapters, and unsupported functions.
- Do not assume a software watchdog alone satisfies the required hardware timeout.

## Expected Outcome

Provide an evidence-backed compatibility matrix, recommended integration approach, and hardware implications. Surface choices requiring user approval; do not finalize GPIO assignments or redesign the hardware without that approval.

## References

- Confirmed hardware baseline
- Primary-source research findings

## Answer

Completed on 2026-10-02 against pinned application and official module source snapshots. Both AllskyTeam/allsky and indi-allsky remain candidates. Investigate indi-allsky first for a non-ZWO USB astronomy camera; evaluate both for supported Pi CSI or ZWO cameras. The exact camera model is the next user decision needed before selecting software.

Both reviewed projects have relevant sensor, variable-duty heater/fan, and direct four-output 28BYJ focusing paths. Their native paths do not establish the full same-address mux, FLX variable-voltage, servo power-removal, freshness, independent 2-second shutdown, and explicit re-arm contract. A single-owner controller service with application adapters is recommended, not yet approved or implemented.

The report distinguishes verified source behavior, recommendations, and evidence gaps. No application installation, runtime testing, or hardware testing was performed. GPIO allocation and the hardware baseline remain unchanged.

## Comments

Deferred by the user as a separate project topic during requirements confirmation on 2026-10-02.

Research subsequently requested and completed; this ticket now awaits human camera/application selection rather than further autonomous implementation.

The user subsequently selected Player One Neptune-C II. Model-specific primary-source research identifies documented testing in the official INDI Player One driver and a corresponding indi-allsky driver choice. The recommendation is now indi-allsky through INDI, subject to user approval and bench acceptance checks; no software has been installed or physically tested.

The user approved indi-allsky as the baseline. A focused source check confirms sensor capacity and heater duty control, but requires custom same-address bus selection, FLX voltage mapping, and independent freshness/liveness interlocks. The research report now includes the concrete compatibility assessment; remaining human decisions concern integration architecture and sensor placement, not application selection.

Subsequently approved: one Pi-side hardware-owner service; external-air SHT30 below the enclosure; dome SHT30 plus TSL2591 inside the dome; dome temperature/humidity-based heater policy; edge-sensitive heartbeat timeout with latched explicit re-arm. The fan requirement is now switched 12V on/off plus RPM feedback, superseding voltage mapping. Transport, freshness limits, thresholds, tach acquisition, and the exact supervision adapter remain design work.

MQTT subsequently approved for indi-allsky/controller telemetry and actuator requests. Topic schema, broker deployment/security, freshness limits, and supervision/re-arm semantics remain design work. Retained requests and broker connectivity cannot act as the hardware heartbeat or automatically re-arm outputs.