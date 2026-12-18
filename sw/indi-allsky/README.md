# indi-allsky configuration

How indi-allsky on the all-sky Pi is set up to show the controller board's sensors. Background and options:
[../../docs/research/visualisation.md](../../docs/research/visualisation.md).

## Sensors: MQTT from allsky-controller (applied 2026-11-11, indi-allsky config version 9)

allsky-controller owns I²C and publishes on the local broker (`localhost:1883`, no TLS, no login). indi-allsky reads
the topics with four `mqtt_broker_sensor` devices (up to 5 topics each; device C since config version 12,
2026-12-13; device D since version 22, 2026-12-16):

| Device | Slot | Value | Topic |
|---|---|---|---|
| A "Dome/Outside" | `sensor_user_10` | dome temperature °C | `allsky/sensor/dome/temp` |
| | `sensor_user_11` | dome RH % | `allsky/sensor/dome/rh` |
| | `sensor_user_12` | dome dew point °C | `allsky/sensor/dome/dewpoint` |
| | `sensor_user_13` | outside temperature °C | `allsky/sensor/air/temp` |
| | `sensor_user_14` | outside RH % | `allsky/sensor/air/rh` |
| B "Sky/System" | `sensor_user_20` | outside dew point °C | `allsky/sensor/air/dewpoint` |
| | `sensor_user_21` | sky illuminance, lux | `allsky/sensor/sky/lux` |
| | `sensor_user_22` | sky brightness from the TSL2591, mag/arcsec² (rough) | `allsky/sensor/sky/sqm` |
| | `sensor_user_23` | fan RPM | `allsky/controller/fan/rpm` |
| | `sensor_user_24` | dome dew margin K (temp − dew point) | `allsky/sensor/dome/dew_margin` |
| C "IR/Lightning" | `sensor_user_30` | IR sky temperature °C (GY-906 object) | `allsky/sensor/sky/ir_temp` |
| | `sensor_user_31` | IR sensor body temperature °C | `allsky/sensor/sky/ir_ambient` |
| | `sensor_user_32` | sky − sensor body K (clouds: closer to 0) | `allsky/sensor/sky/ir_delta` |
| | `sensor_user_33` | AS3935 strikes in the last 15 min | `allsky/sensor/lightning/count_15min` |
| | `sensor_user_34` | distance of the latest strike km (`nan`: none / out of range) | `allsky/sensor/lightning/distance_km` |
| D "Controller" | `sensor_user_40` | heater duty % | `allsky/controller/heater/duty` |
| | `sensor_user_41` | Pi CPU temperature °C | `allsky/controller/pi/cpu_temp` |

Web charts (`CHARTS.CUSTOM_SLOT_1…9`): dome temp, dome dew point, dew margin, outside temp, outside RH, sky SQM,
sky lux, fan RPM, outside dew point. All nine slots are used, so device C has no indi-allsky chart; the controller
dashboard charts the IR values.

In label templates use e.g. `{sensor_user_10:0.1f}`. indi-allsky reserves `sensor_user_0`…`9`.

**Caveat:** indi-allsky's MQTT sensor keeps the last value forever. The controller publishes `nan` for an invalid
reading, so a dead sensor shows as `nan`, not as a stale number.

## Meteor detection (config version 10, 2026-11-11)

`DETECT_METEORS` is on: indi-allsky runs Hough line detection on every frame and stores the count in the image
record (`detections`). `DETECT_DRAW` was on in version 10 and is **off since version 11** (2026-11-26). It is a
set-up overlay: it draws the ADU ROI box, the keogram meridian line, the detected lines and an upside-down
"MARK DETECTIONS ENABLED" label (drawn before the image flip). Turn it on briefly to check the ROI or the mask. **Once the camera is outside, set
`DETECT_MASK`** to a mask image (white = sky, black = horizon, trees, the mount); without it, edges in the scene can
trigger detections. The dashboard lists frames with detections from the last 24 h, and shows the realtime keogram
and the latest nightly keograms.

## Focuser (config version 13, 2026-12-14)

`FOCUSER.CLASSNAME = blinka_focuser_28byj_64` on pins `D16/D20/D21/D26` (J43, coils 1-2-3-4, verified on the bench).
**Never indi-allsky's default pins** (D17/D18/D27/D22): D17 is the watchdog heartbeat. Only the web app's focus page
opens the four lines, for each move, and releases them afterwards. A step of 90° takes about 5 s (5 ms per half-step).
The 28BYJ-48 gearbox has visible backlash: approach focus from the same direction. The motor only has power while
allsky-controller runs (PERMIT).

## Image label and north (config version 18, 2026-12-16)

[`apply_overlay_config.py`](apply_overlay_config.py) replaces the stock label: exposure and camera temperature top
left; time, sunset/sunrise, moon and ISS top right; an environment panel bottom left (dome and outside temperature,
RH, dew point, dew margin, IR sky temperature and sky − sensor difference, TSL2591 SQM, star count, Kp, lightning,
fan). Dropped: lat/long, the planet list, smoke (US-only data), stretch/stacking.

North is measured from the Moon's centroid against its computed azimuth. The image is an **unmirrored sky view**
(E is 90° counterclockwise of N); `IMAGE_FLIP_H` + `IMAGE_FLIP_V` together are only a 180° rotation, but indi-allsky
swaps the E/W letters whenever `FLIP_H` is on, so `CARDINAL_DIRS.SWAP_EW = true`. The letters sit at
`LENS_AZIMUTH` + k·90°, clockwise from the image top; `KEOGRAM_ANGLE` turns the image so the keogram strip runs
north–south. After the camera was turned on 2026-12-16, north is 355° clockwise from the top (±2°): `LENS_AZIMUTH = 355`,
`KEOGRAM_ANGLE = -5`. If the camera is turned again, re-measure and change `NORTH_CW_DEG` in the script.

Graphic overlays (config version 20): the **lightgraph** (day / dusk / night bar with hour labels and a "now" marker)
at the top centre, so `CARDINAL_DIRS.OFFSET_TOP = 75` keeps the N letter below it; the **sun and moon orbs** on the
frame edge at their azimuth (`ORB_PROPERTIES.MODE = az`, `RETROGRADE = true` because azimuth runs counterclockwise
here, `AZ_OFFSET = 360 − north`). indi-allsky maps azimuth linearly along the frame perimeter, so an orb is exact
only at the four cardinal points and can be ~15° off in between.

## Framing: centred round image (config version 24, 2026-12-16)

Measured on a night frame (circle fit, rms 1.6 px): the lens image circle is **D ≈ 1590 px**, centred at
(1354, 734) in the flipped 2712 × 1538 frame, so it is **taller than the sensor** and sits 35 px above the centre
(≈0.1 mm lens/sensor decentre). The sensor cut ~60 px off the top and ~10 px off the bottom, and the
16:9 frame left the circle touching the top and bottom edges. Outside the edge a faint scatter halo (2–7 ADU, with
concentric ripples) reaches r ≈ 840 px. A thin dark arc at r 771–783 px runs through the lower-left quadrant (≈100°–195°,
clockwise from the image's +x axis). It stayed in place in the frame when the camera was turned, so it belongs to the camera or dome, not the scene.
There are no ghost reflections inside the circle; the bright spots at the edge are street lights on the horizon.

[`apply_overlay_config.py`](apply_overlay_config.py) sets:

- `LENS_OFFSET_X = -2`, `LENS_OFFSET_Y = 35` (+Y = up, in the flipped frame): the circle mask and the cardinal
  letters are centred on the lens, not on the frame.
- `IMAGE_CIRCLE_MASK`: D 1452, blur 15. The mask must stay inside the sensor (734 px from the centre to its top
  edge), or the top shows a flat chord. So the outer ~67 px ring (roughly the lowest 8° of altitude: trees,
  street lights), the halo and the dark arc are blacked out. **Only the saved image is masked**: star count, meteor
  detection, SQM and the keogram run earlier on the full frame.
- `IMAGE_BORDER` top 109 / bottom 39: the frame becomes 2712 × 1686 with the circle in the middle (118 / 116 px above
  and below, measured). The lightgraph and the N letter sit in the top margin.
- `CARDINAL_DIRS.DIAMETER = 1516`: the letters ride just outside the circle instead of at the frame edges.

To keep the full horizon instead, set the mask to D 1600 and the border to top 171 / bottom 101 (version 23). The
circle then has a flat top where the sensor ends. A real fix would need a lens with a smaller image circle, or a
larger sensor. If the camera or lens is moved, re-measure the centre.

## VirtualSky constellations (indi-allsky 2026.12, config version 26, 2026-12-16)

The web viewer `https://<pi>/indi-allsky/virtualsky` draws stars (to mag 4.5) with names, constellation lines and
names, the planets and the Sun/Moon over the latest image, for the image's own time. It is **web only**: saved
images and timelapses carry no overlay. Options: [docs/research/sky-overlays.md](../../docs/research/sky-overlays.md).

Its fisheye model is equisolid with the centre at (W/2 + `OFFSET_X`, H/2 − `OFFSET_Y`) of the final image, the
horizon on a circle of `IMAGE_CIRCLE_DIAMETER`, `LENS_AZIMUTH` at the top and east to the left (our image is an
unmirrored sky view, so no flip). `apply_overlay_config.py` sets the measured start: north 355°, D 1590, offset
(−2, 0) in the 2712 × 1686 frame. The page reads these from the camera record, which the capture process refreshes
after a config reload.

**Not calibrated yet.** indi-allsky's lens solver (Image Viewer → VirtualSky → Solve, or
`indi_allsky/lens_solver` directly) needs a clear, moonless night frame taken **after** the camera was turned on
2026-12-16. None exists yet. Frames from 13–15 Dec are indoors (hot pixels only), the 17:20 frame on 16 Dec is
twilight with the Moon and the old orientation, and the rest of 16 Dec is overcast; all of them matched 1–7 stars
(it needs 40). On the first clear night, solve on a frame with a high star count, check the overlay, and save:
the solver then writes `VIRTUALSKY.CALIBRATION` and refines north, diameter and offset, and
`apply_overlay_config.py` keeps a saved calibration.

## Status hook (config version 21, 2026-12-16)

[`status_hook.py`](status_hook.py) is indi-allsky's image pre-save hook (`IMAGE_SAVE_HOOK_PRE`). indi-allsky runs it
before every image with a bare environment (no PATH/HOME; the sensor slots as `SENSOR_USER_n`, `nan` when invalid)
and a 5 s timeout; it writes `custom_1`…`custom_3` for the label:

| Variable | Content |
|---|---|
| `custom_1` | status words, most urgent first: `SENSOR FAIL: dome/outside/IR`, `LIGHTNING`, `DEW RISK` (dome dew margin < 3 K), `CLEAR` / `PARTLY CLOUDY` / `CLOUDY` (IR sky − sensor ≤ −20 K / between / ≥ −10 K), `FOG?` (outside RH ≥ 95 % and dew spread < 1 K); `OK` if none |
| `custom_2` | lightning in words: `none in 15 min`, `3 in 15 min, last 12 km` |
| `custom_3` | 30-minute trends (↑ ↓ →) of the outside temperature, the IR difference and the dome dew margin; empty for the first 25 min |

The history for the trends is kept in `/var/tmp/allsky-status-hook.json` (45 min). **The cloud thresholds are first
guesses**: calibrate them against the star count on clear and overcast nights. Tests: `python -m pytest
sw/indi-allsky/test_status_hook.py`.

Install / update (the path is `HOOK_PATH` in `apply_overlay_config.py`):

```
ssh allsky 'mkdir -p ~/indi-allsky-hooks'
scp sw/indi-allsky/status_hook.py allsky:indi-allsky-hooks/
ssh allsky 'chmod 755 ~/indi-allsky-hooks/status_hook.py'
```

**Don't save an indi-allsky web config form that was opened before a scripted load:** it writes the whole config
back and undoes the load (version 16 undid version 15 this way).

A config reload (`systemctl --user reload indi-allsky`) takes effect about 30 s after the signal; the frame in progress
still uses the old config.

## Apply / revert

[`apply_sensor_config.py`](apply_sensor_config.py) and [`apply_overlay_config.py`](apply_overlay_config.py) edit a
dumped config (the commands are in their docstrings) and the result is loaded as a new config version. Versions:
8 = before this work, 9 = MQTT sensors and charts, 10 = plus meteor detection, 12 = plus device C (IR / lightning),
13 = plus the focuser, 17 = focus mode off, 18 = plus the new label and north, 20 = plus the lightgraph and
azimuth orbs, 21 = plus the status hook, 22 = plus device D and the heater line, 23 = full circle centred with a border, 24 = round mask inside the sensor (framing), 25 = the same config migrated by the indi-allsky 2026.12 upgrade,
26 = plus VirtualSky. **Versions ≤ 24 belong to indi-allsky 2025.09**: don't revert to them on 2026.12 (to go back,
see the upgrade backup in [../README.md](../README.md)). Revert with `./virtualenv/indi-allsky/bin/python3 config.py revert --id <n>` and
restart indi-allsky
(`systemctl --user restart indi-allsky`).
