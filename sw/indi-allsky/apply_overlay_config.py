"""Redesign indi-allsky's image label (environment panel from the allsky-controller sensors) and set the true north.

Run on the Pi with indi-allsky's own python:
    cd ~/indi-allsky
    ./virtualenv/indi-allsky/bin/python3 config.py dump > /tmp/cfg.json
    python3 apply_overlay_config.py /tmp/cfg.json /tmp/cfg-new.json
    ./virtualenv/indi-allsky/bin/python3 config.py load -c /tmp/cfg-new.json --force
    systemctl --user reload indi-allsky
Revert with `config.py list` and `config.py revert --id <previous id>`.

North (measured 2026-12-16 from the Moon's centroid against its ephem position, +-2 deg): the image is an unmirrored
sky view (E is 90 deg counterclockwise of N). Before the camera was turned, north was 324 deg clockwise from the top
(three frames); after it was turned that evening, 355 deg (21:09 frame). IMAGE_FLIP_H + IMAGE_FLIP_V
together are a 180 deg rotation, but indi-allsky swaps the E/W letters whenever FLIP_H is on, so SWAP_EW undoes that.
The letters sit at LENS_AZIMUTH + k*90 deg, clockwise from the image top, in the final image.
If the camera is turned, re-measure and change NORTH_CW_DEG.
"""

import json
import sys

NORTH_CW_DEG = 355.0  # where true north is in the final image, degrees clockwise from the top

# Image circle, measured 2026-12-16 on a night frame (2712 x 1538, after the flips; threshold fit, rms 1.6 px):
# centre (1354, 734), edge r = 792..795 px. The circle (D ~1590) is taller than the sensor (1538), so it was cut
# ~60 px at the top and ~10 px at the bottom and sat 35 px above the frame centre. Outside the edge a faint
# scatter halo (2-7 ADU) runs out to r ~840 px.
SENSOR_W, SENSOR_H = 2712, 1538
CIRCLE_CX, CIRCLE_CY = 1354, 734
CIRCLE_D = 1590  # lens image circle, taken as the horizon circle until the lens solver fits it
# The sensor's top edge is only 734 px from the centre, so a full-size circle shows a flat chord there (the sky
# beyond it never reached the sensor). The mask is therefore round and inside the sensor: r 726, BLUR 15 fades it
# out by r ~733. That drops the outer ~67 px ring (roughly the lowest 8 deg of altitude: trees, street lights),
# the scatter halo and a thin dark arc at r 771..783 in the lower left. Only the saved image is masked: star,
# meteor, SQM and keogram processing run before it on the full frame.
CIRCLE_MASK_D = 1452
DIRS_D = 1516  # cardinal letters on a ring just outside the masked circle (r 758)
MARGIN_TOP = 109  # final circle centre y = 734 + 109 = 843: the N letter lands at y 85, below the lightgraph

# Sensor slots: see apply_sensor_config.py and README.md.
LABEL_TEMPLATE = """\
# size:30
# xy:15,15 (Upper Left)
# anchor:la
# color:0,150,0
Exposure {exposure:0.1f} s   Gain {gain:d}
# color:80,80,180
Camera {temp:0.1f}°{temp_unit:s}
# xy:-15,15 (Upper Right)
# anchor:ra
# color:150,0,0
{timestamp:%Y.%m.%d %H:%M:%S}
# color:150,150,150
Sunset {sun_next_set:s}   Sunrise {sun_next_rise:s}
Moon {moon_phase:0.0f}%  alt {moon_alt:0.0f}°
ISS {iss_up:s} [{iss_next_h:0.1f}h/{iss_next_alt:0.0f}°]
# xy:15,-305 (Lower Left: environment panel; custom_1..3 come from status_hook.py)
# anchor:la
# color:230,200,60
{custom_1}
# color:190,190,190
Dome {sensor_user_10:0.1f}°C  {sensor_user_11:0.0f}%  dew {sensor_user_12:0.1f}°C  margin {sensor_user_24:0.1f} K
Outside {sensor_user_13:0.1f}°C  {sensor_user_14:0.0f}%  dew {sensor_user_20:0.1f}°C
# color:0,150,150
Sky IR {sensor_user_30:0.1f}°C  (sky - sensor {sensor_user_32:0.1f} K)   stars {stars:d}
SQM {sensor_user_22:0.1f} mag/arcsec²   Kp {kpindex:0.1f}
# color:170,120,0
Lightning {custom_2}
# color:190,120,80
Heater {sensor_user_40:0.0f} %   fan {sensor_user_23:0.0f} rpm   Pi CPU {sensor_user_41:0.0f}°C
# color:150,150,150
{custom_3}
# color:200,200,200 (default color)
# additional labels will be added here
"""


HOOK_PATH = "/home/allsky/indi-allsky-hooks/status_hook.py"  # install: see README.md


def apply(c: dict) -> dict:
    c["IMAGE_LABEL_TEMPLATE"] = LABEL_TEMPLATE
    c["IMAGE_SAVE_HOOK_PRE"] = HOOK_PATH
    c["LENS_AZIMUTH"] = NORTH_CW_DEG
    c["CARDINAL_DIRS"]["SWAP_EW"] = True
    c["CARDINAL_DIRS"]["SWAP_NS"] = False
    # The keogram strip is cut from the final image after rotating it by this angle (cv2: positive = counterclockwise);
    # turning the image clockwise by the north offset makes the strip run north-south.
    c["KEOGRAM_ANGLE"] = -(360.0 - NORTH_CW_DEG) if NORTH_CW_DEG > 180 else NORTH_CW_DEG
    # Sun and moon orbs on the frame edge at their azimuth. indi-allsky's azimuth mode puts 0 deg at the top centre
    # and runs clockwise along the perimeter (linear in perimeter length, so only the four cardinal points are exact);
    # this image runs counterclockwise, so RETROGRADE, and the offset turns 0 deg to north: 360 - (az + off) = N - az.
    c["ORB_PROPERTIES"].update({"MODE": "az", "RETROGRADE": True, "AZ_OFFSET": (360.0 - NORTH_CW_DEG) % 360})
    # Day / dusk / night bar with a "now" marker, top centre.
    c["LIGHTGRAPH_OVERLAY"]["ENABLE"] = True
    # The bar and its hour labels take y 10..~60; OFFSET_TOP is the smallest y of a direction letter, so N goes below.
    c["CARDINAL_DIRS"]["OFFSET_TOP"] = 75
    # Framing: indi-allsky flips, crops, applies the circle mask, then adds the border. LENS_OFFSET is measured from
    # the frame centre in the flipped image (+Y = up); the mask and the direction letters use it, the letters also
    # correct for an uneven border. The border pads the frame so the whole circle fits and sits in the middle.
    c["LENS_OFFSET_X"] = CIRCLE_CX - SENSOR_W // 2
    c["LENS_OFFSET_Y"] = SENSOR_H // 2 - CIRCLE_CY
    c["IMAGE_CIRCLE_MASK"].update({"ENABLE": True, "DIAMETER": CIRCLE_MASK_D, "BLUR": 15, "OPACITY": 100,
                                   "OUTLINE": False})
    final_h = 2 * (CIRCLE_CY + MARGIN_TOP)
    c["IMAGE_BORDER"].update({"TOP": MARGIN_TOP, "BOTTOM": final_h - SENSOR_H - MARGIN_TOP, "LEFT": 0, "RIGHT": 0})
    c["CARDINAL_DIRS"]["DIAMETER"] = DIRS_D
    # VirtualSky planetarium over the image in the web viewer (indi-allsky >= 2026.02; /indi-allsky/virtualsky).
    # Its fisheye: centre = (W/2 + OFFSET_X, H/2 - OFFSET_Y) of the final image, horizon circle IMAGE_CIRCLE_DIAMETER,
    # sky azimuth LENS_AZIMUTH at the top, east to the left. These are the measured starting values; the lens solver
    # (calibrate on a clear, moonless night) refines them and adds the radial distortion.
    final_w = SENSOR_W + c["IMAGE_BORDER"]["LEFT"] + c["IMAGE_BORDER"]["RIGHT"]
    vs = c.setdefault("VIRTUALSKY", {})
    if not vs.get("CALIBRATION_ENABLED"):  # never overwrite a solved calibration
        vs.update({"IMAGE_CIRCLE_DIAMETER": 2 * round(CIRCLE_D / 2),
                   "OFFSET_X": CIRCLE_CX + c["IMAGE_BORDER"]["LEFT"] - final_w // 2,
                   "OFFSET_Y": final_h // 2 - (CIRCLE_CY + MARGIN_TOP),
                   "LATITUDE_OFFSET": 0, "LONGITUDE_OFFSET": 0})
    vs.update({"CONSTELLATIONS": True, "CONSTELLATIONLABELS": True, "SHOWSTARS": True, "SHOWSTARLABELS": True,
               "SHOWPLANETS": True, "SHOWPLANETLABELS": True, "MAGNITUDE": 4.5, "PRECESSION": True})
    return c


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    with open(src, encoding="utf-8") as f:
        cfg = json.load(f)
    old = {k: cfg[k] for k in ("LENS_AZIMUTH", "KEOGRAM_ANGLE")} | {"SWAP_EW": cfg["CARDINAL_DIRS"]["SWAP_EW"]}
    new = apply(cfg)
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(new, f, indent=4, ensure_ascii=False)
    print("before:", old)
    print("after: ", {"LENS_AZIMUTH": new["LENS_AZIMUTH"], "KEOGRAM_ANGLE": new["KEOGRAM_ANGLE"],
                      "SWAP_EW": new["CARDINAL_DIRS"]["SWAP_EW"]})
    print("orbs:  ", new["ORB_PROPERTIES"], " lightgraph:", new["LIGHTGRAPH_OVERLAY"]["ENABLE"])
    print("frame: ", {k: new[k] for k in ("LENS_OFFSET_X", "LENS_OFFSET_Y", "IMAGE_BORDER", "IMAGE_CIRCLE_MASK")},
          " dirs D:", new["CARDINAL_DIRS"]["DIAMETER"])
    print("virtualsky:", new["VIRTUALSKY"])
