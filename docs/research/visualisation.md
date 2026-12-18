# Sensors on screen: options and proposal (2026-11-11)

**Status:** step 1 (data path) and step 3 (web charts) are done; see [sw/indi-allsky/README.md](../../sw/indi-allsky/README.md).
A dashboard runs **on the Pi** at `/allsky/dashboard/` ([sw/controller/README.md](../../sw/controller/README.md#dashboard)),
so step 4 (Home Assistant/Grafana) is optional. Open: step 2 (image label panel), the status hook, and the sky
events below (aircraft, meteors, lightning, cloud sensor).

Goal: show all board sensors on the camera image and in the web UI, with a better-looking overlay than the stock
template.

## What indi-allsky offers (checked on the Pi, `indi_v2025.08.1-145`)

| Feature | How | State on the Pi |
|---|---|---|
| **Image label** | `IMAGE_LABEL_TEMPLATE`: Python format codes plus `# xy:`, `# anchor:`, `# color:`, `# size:` lines. Variables include `{sensor_user_N}`, `{sensor_temp_N}`, `{sqm}`, `{stars}`, `{kpindex}`, `{moon_phase}`, `{sun_alt}`, `{custom_1}`…`{custom_9}` | Stock template: time, lat/long, satellites, planets, exposure, gain, camera temperature |
| **Sensor input** | Sensor devices A–D (this version; the older note said A–F). `MqttBrokerSensor` = 5 float topics per device | A = SHT3x direct (I²C1), B = TSL2591 direct (I²C1): conflicts with the controller owning I²C |
| **User slots** | `sensor_user_0`…`59`. **0–9 are reserved** by indi-allsky (2 = dew point, 3 = frost point, 4 = fan duty, 5 = heat index, 6 = wind direction, 7 = SQM, 8/9 = camera SQM) | Use 10+ |
| **Web charts** | `CHARTS.CUSTOM_SLOT_1…9` → any `sensor_user_N`, shown on the chart page next to SQM/stars/exposure | Points at slots 10–18 |
| **Pre-save hook** | `IMAGE_SAVE_HOOK_PRE`: a script that writes JSON; its `custom_1`…`custom_9` strings become label variables | Unused. Lets us add computed text (status words, trends) without spending sensor slots |
| **Graphic overlays** | Lightgraph (day/dusk/night bar with a "now" marker), sun/moon orbs, moon phase image, cardinal directions, logo, fish-eye → panorama | Moon and cardinals on; lightgraph off |
| **Products** | Keograms, star trails, timelapses; MQTT publishing of SQM/stars/exposure | Running |

## What others do (community)

- **Overlay text panels** are the norm: a compact block of environment data in one corner, the time on top, and
  colour used sparingly. AllskyTeam's Allsky has a drag-and-drop overlay editor with an Environment module
  (temperature/humidity/dew point) feeding a dew-heater module. indi-allsky does the same with its label template.
- **Sky quality** as mag/arcsec²: from the camera (indi-allsky's SQM) and/or a light sensor. AllskyTeam's
  `allsky_light` module turns a TSL2591 reading into an approximate SQM. **Star count** is used as the
  objective "is it clear" number.
- **Long-term dashboards** go outside the camera: **Home Assistant** (it has an official indi-allsky integration over
  MQTT, with dew point and SQM as entities), or **InfluxDB + Grafana** (AllskyTeam has an `allsky_influxdb` module).
  Both need the MQTT data reachable from the LAN.
- **Cloud detection** from images (ML classifiers, star-count thresholds) as a safety signal. This is a later topic.

## Sky events: what all-sky cameras show beyond sensors

Checked against indi-allsky on the Pi (config dump 2026-11-11) and the wider community.

| Event | What it shows | Source | Extra hardware | indi-allsky here | Effort |
|---|---|---|---|---|---|
| **Satellites / ISS / Tiangong / Hubble** | Name, altitude, direction, next pass; labels on the image | TLEs from CelesTrak, computed locally | none | **On** (`SATELLITE_TRACK`, the label shows ISS/Tiangong/Hubble) | done; tune the list and add the next visible pass to the dashboard |
| **Aircraft (ADS-B)** | Callsign, distance, altitude angle, direction on the image | Local receiver (dump1090/readsb on an RTL-SDR stick, ~25 € + 1090 MHz antenna), or online APIs: **adsb.lol, adsb.fi, OpenSky** (free, keyless, rate-limited) | optional | Off. indi-allsky reads only a dump1090 `aircraft.json` URL (the Apache alias already exists) | low with an SDR stick; medium without (a small script that serves `aircraft.json` from an API) |
| **Meteors / plane and satellite trails** | Detected streaks marked, saved frames | Line detection on each image (`detectLines.py`), with a mask for the horizon/obstructions | none | **Off** (`DETECT_METEORS: false`) | low: turn on, draw a mask |
| **Aurora** | Kp index, aurora probability | NOAA SWPC (Kp, OVATION) | none | **On** (Kp 0.67 in the label) | done; chart Kp on the dashboard |
| **Thunderstorms / lightning** | Strike count and distance, storm approaching | **AS3935 lightning sensor** (I²C/SPI module, ~10–40 km range; indi-allsky has `lightningSensorAs3935`), or the **Blitzortung.org** network (community data, used e.g. via the Home Assistant Blitzortung integration, 100 km radius; no official public API) | AS3935 module optional | Not configured | AS3935: medium (a fourth I²C port or a bus spare on J60/J62); Blitzortung: medium |
| **Clouds** | Clear / cloudy, cloud cover % | **IR sky thermometer (MLX90614)**: sky − ambient temperature; supported by indi-allsky and shown by the AllSkyKamera network. Also **star count** (already computed) and ML image classifiers | MLX90614 optional | Star count on | MLX90614: low (I²C, same bus as the dome sensors) |
| **Smoke / haze** | Smoke rating | NOAA HMS (North America only) | none | On, "No Data" (outside the US) | drop it from the label |
| **Planets, moon, sun** | Altitudes, moon phase image, sun/moon orbs, day/night bar | Computed locally | none | Planets and the moon image on; orbs and the lightgraph off | low |
| **Products** | Keogram, star trails, timelapse, panorama | Computed nightly | none | Keogram and star trails on | done |

Notes: ADS-B over an API depends on the network and on public feeders near the site. A local SDR also sees
low-altitude traffic and keeps working offline. Lightning from the AS3935 is noisy indoors (disturbers) and wants
outdoor placement and tuning. Blitzortung covers wide areas reliably.

## Proposal

**1. Data path: the controller owns I²C; indi-allsky reads MQTT.** Replace devices A/B (direct I²C) with two MQTT
broker sensors on `localhost:1883` (TLS off). The controller adds two derived values: the dome **dew margin** and an
**SQM estimate from the TSL2591**.

| Device | Slot | Topic |
|---|---|---|
| A "Dome / outside" | 10–14 | dome temp, dome RH, dome dew point, outside temp, outside RH |
| B "Sky / system" | 20–24 | outside dew point, sky lux, sky SQM (TSL), fan RPM, dome dew margin |

**2. Image label: a redesigned template.** The time and camera data stay at the top. A new environment panel goes
in the bottom left:

```
DOME     27.8°C  37%  dew 11.6°C   margin 16.2 K
OUTSIDE  25.4°C  40%  dew 10.8°C
SKY      21.4 mag/arcsec²  (camera 21.1)   stars 312
FAN      2700 rpm          {custom_1}            ← status word from the hook: OK / DEW RISK / SENSOR FAIL
```

A pre-save hook reads `allsky/controller/state` (retained) and fills `custom_1`…`custom_3` with status words and
trend arrows (↑↓ over 30 min). Colour per line (one colour per row, since the template can't colour conditionally).
Turn on the **lightgraph** bar at the top and the sun/moon **orbs**. Thin out the stock planet/satellite list.

**3. Web charts:** chart slots 1–9 → dome temp, dome dew point, dew margin, outside temp, outside RH, sky SQM (TSL),
sky lux, fan RPM, outside dew point.

**4. Optional, outside the Pi:** Home Assistant or Grafana for long-term history. This needs the broker reachable
from the LAN (a second, authenticated listener), or an MQTT bridge to an existing broker.

Sources: indi-allsky wiki ([Image Labels](https://github-wiki-see.page/m/aaronwmorris/indi-allsky/wiki/Image-Labels),
[Sensors](https://github-wiki-see.page/m/aaronwmorris/indi-allsky/wiki/Sensors),
[MQTT Broker Publishing](https://github.com/aaronwmorris/indi-allsky/wiki/MQTT-Broker-Publishing)),
[AllskyTeam allsky-modules](https://github.com/AllskyTeam/allsky-modules),
[Allsky overlay docs](https://alex-developer.github.io/docs/allsky_guide/overlays/overview.html),
[Home Assistant indi-allsky integration](https://www.home-assistant.io/integrations/indi_allsky/),
[Allsky dashboard with Home Assistant](https://openastronomy.substack.com/p/an-allskycam-dashboard-using-homeassistant).
