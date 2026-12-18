"""Bench test for the 28BYJ-48 focus stepper on J43 (ULN2003, BCM 16/20/21/26 = coils 1-2-3-4).

Turns the output shaft forward by --deg, waits, and turns it back the same amount, with the half-step sequence
indi-allsky's focuser_28byj uses. Coils are de-energised at the end. The motor only has power while the
controller service runs (PERMIT high), so run this with the service up.

    sudo /opt/allsky-controller/venv/bin/python stepper_test.py [--deg 90] [--ms 2] [--order 1234]

--order permutes the coil lines (e.g. 1324) when the motor buzzes instead of turning.
"""

import argparse
import time

import gpiod
from gpiod.line import Direction, Value

PINS = (16, 20, 21, 26)
SEQ = ((1, 0, 0, 0), (1, 1, 0, 0), (0, 1, 0, 0), (0, 1, 1, 0),
       (0, 0, 1, 0), (0, 0, 1, 1), (0, 0, 0, 1), (1, 0, 0, 1))
HALF_STEPS_PER_REV = 4096  # 64 half-steps per motor turn x 1:64 gearbox


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--deg", type=float, default=90.0)
    ap.add_argument("--ms", type=float, default=2.0, help="time per half-step")
    ap.add_argument("--order", default="1234")
    ap.add_argument("--chip", default="/dev/gpiochip0")
    a = ap.parse_args()
    pins = [PINS[int(c) - 1] for c in a.order]
    n = round(a.deg / 360 * HALF_STEPS_PER_REV)
    off = {p: Value.INACTIVE for p in pins}
    with gpiod.request_lines(a.chip, consumer="stepper-test",
                             config={tuple(pins): gpiod.LineSettings(direction=Direction.OUTPUT,
                                                                     output_value=Value.INACTIVE)}) as req:
        try:
            for label, seq in (("forward", SEQ), ("back", SEQ[::-1])):
                t0 = time.monotonic()
                for i in range(n):
                    req.set_values({p: Value.ACTIVE if v else Value.INACTIVE for p, v in zip(pins, seq[i % 8])})
                    time.sleep(a.ms / 1000)
                req.set_values(off)
                print(f"{label}: {n} half-steps ({a.deg:g} deg) in {time.monotonic() - t0:.1f} s", flush=True)
                time.sleep(2)
        finally:
            req.set_values(off)


if __name__ == "__main__":
    main()
