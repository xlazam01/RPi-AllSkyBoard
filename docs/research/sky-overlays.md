# Sky overlays on the all-sky image: options (2026-12-16)

**Status:** route A is done: indi-allsky upgraded to `indi_v2026.12.01`, and VirtualSky shows constellations, star
names and planets, still uncalibrated. See "VirtualSky constellations" in [sw/indi-allsky/README.md](../../sw/indi-allsky/README.md).
Earlier sensor and event research: [visualisation.md](visualisation.md).

## What indi-allsky draws

| Version | Stars / constellations | Satellites | Aircraft |
|---|---|---|---|
| 2025.09 (before the upgrade) | none | text in the label (ISS, Tiangong, Hubble, bright passes) | text in the label, from a dump1090 `aircraft.json` |
| 2026.02+ | **VirtualSky** web viewer: stars, lines, names, planets, with an astrometric **lens solver** | text | text |
| 2026.02+ | **IMAGE_OVERLAY**: blends a PNG (RGBA, also from `file://`) into every frame after the flips, before the label; reloaded every ≥ 60 s | — | — |

Nothing in indi-allsky puts a satellite or aircraft marker at its sky position.

## Layers considered

| Layer | Data | Route |
|---|---|---|
| Alt-az grid, horizon rings | geometry | B |
| Constellation lines and names, star names, planets, ecliptic | catalogue + ephemeris | **A (done)**, B |
| Milky Way outline | geometry | B |
| Satellites at their position (ISS, Starlink trains) | CelesTrak TLEs + skyfield | C, or B as predicted tracks |
| Aircraft at their position (callsign, altitude, type) | RTL-SDR + readsb (~25 €), or adsb.lol / adsb.fi | C, or B as tracks |
| Meteor shower radiants | IMO calendar | B, C |
| Detected streaks classified meteor / satellite / plane | `DETECT_METEORS` + the TLE and ADS-B layers | B, C |
| Telescope pointing (Esprit field) | mount position from N.I.N.A. on the AstroPC | B, C |
| Aurora oval edge | NOAA SWPC OVATION / Kp | B, C |

Routes:

- **A:** VirtualSky in the web viewer. Live, but not in saved images.
- **B:** the controller renders a full-frame transparent PNG that `IMAGE_OVERLAY` burns into every frame. The 60 s
  reload is fine for slow layers. Fast movers have to be drawn as predicted tracks.
- **C:** an SVG layer on the controller dashboard, drawn for each frame's timestamp. Exact for satellites and
  aircraft, but not in saved images.

All three routes share one lens model. Fit it once with the lens solver, then reuse it for B and C.

## Community

- AllskyTeam Allsky: virtualsky on its website. Users align it by hand, or with a star-matching fitter
  ([PR 5236](https://github.com/AllskyTeam/allsky/pull/5236), 0.2–0.5° on a few cameras). Its ADS-B module gives
  az/el/text variables only ([docs](https://alex-developer.github.io/docs/allsky_modules/extra/adsb.html)).
- [allskyhub PR 135](https://github.com/benhartwich/allskyhub/pull/135): constellation lines drawn server-side from a
  fitted lens model.
- [AllSkEye](https://allskeye.com/userdocs/star___planet_overlay.htm): star and planet markers burned in, from computed
  positions.
- [allsky-meteordetect](https://github.com/benhartwich/allsky-meteordetect): rejects satellite and aircraft streaks
  using their continuation across frames. Includes a fisheye calibration tool.
- indi-allsky: [VirtualSky wiki](https://github-wiki-see.page/m/aaronwmorris/indi-allsky/wiki/VirtualSky),
  [v2026.02.01 notes](https://newreleases.io/project/github/aaronwmorris/indi-allsky/release/indi_v2026.02.01),
  [ADS-B wiki](https://github-wiki-see.page/m/aaronwmorris/indi-allsky/wiki/ADS%E2%80%90B-Aircraft-Tracking).
