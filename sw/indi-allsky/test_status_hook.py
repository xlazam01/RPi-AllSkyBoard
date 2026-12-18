"""Tests for status_hook.py: python -m pytest sw/indi-allsky/test_status_hook.py"""

import json
import math
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import status_hook as sh  # noqa: E402

GOOD = {10: 15.7, 11: 45, 12: 3.9, 13: 1.7, 14: 80, 20: -1.5, 22: 17.8, 23: 0, 24: 11.8,
        30: -25.0, 31: 2.0, 32: -27.0, 33: 0, 34: math.nan}


def env(**over):
    vals = dict(GOOD)
    for k, x in over.items():
        vals[sh.SLOT[k]] = x
    return {f"SENSOR_USER_{slot}": f"{x:0.3f}" for slot, x in vals.items()}


def words(**over):
    return sh.status_words(sh.read_values(env(**over)))


def test_clear_night_is_just_clear():
    assert words() == "CLEAR"


def test_sky_thresholds():
    assert words(ir_delta=-20.0) == "CLEAR"
    assert words(ir_delta=-15.0) == "PARTLY CLOUDY"
    assert words(ir_delta=-10.0) == "CLOUDY"
    assert words(ir_delta=-1.1) == "CLOUDY"


def test_tonights_fog():
    # 2026-12-16 21:13: outside 1.7 C, 96 %, dew 1.2 C, sky - sensor -1.1 K
    assert words(air_rh=96, air_dew=1.2, ir_delta=-1.1) == "CLOUDY  FOG?"


def test_urgent_words_first():
    w = words(dome_temp=math.nan, strikes=3, dew_margin=2.0, ir_delta=-12)
    assert w == "SENSOR FAIL: dome  LIGHTNING  DEW RISK  PARTLY CLOUDY"


def test_nan_ir_gives_no_sky_word_but_a_failure():
    assert words(ir_sky=math.nan, ir_delta=math.nan) == "SENSOR FAIL: IR"


def test_lightning_text():
    v = sh.read_values(env())
    assert sh.lightning_text(v) == "none in 15 min"
    v = sh.read_values(env(strikes=3, strike_km=12.4))
    assert sh.lightning_text(v) == "3 in 15 min, last 12 km"
    v = sh.read_values(env(strikes=1, strike_km=math.nan))
    assert sh.lightning_text(v) == "1 in 15 min, distance n/a"


def test_garbage_env_value_reads_as_nan():
    v = sh.read_values({"SENSOR_USER_13": "abc"})
    assert math.isnan(v["air_temp"])


def test_trend_needs_25_min_of_history():
    hist = []
    t0 = 1_000_000.0
    for i in range(5):  # 20 min
        _, hist = sh.build(env(air_temp=2.0 - 0.1 * i), hist, t0 + i * 300)
    assert sh.trend_text(hist, t0 + 4 * 300) == ""


def test_trend_over_30_min():
    hist = []
    t0 = 1_000_000.0
    for i in range(7):  # 0..30 min, outside cools 0.25 K per 5 min, sky clouds over 1 K per 5 min
        data, hist = sh.build(env(air_temp=2.0 - 0.25 * i, ir_delta=-25 + i, dew_margin=11.8), hist, t0 + i * 300)
    assert data["custom_3"] == "30 min: outside ↓1.5 K   sky IR ↑6.0 K   dew margin →0.0 K"


def test_history_is_pruned():
    hist = [{"t": 0.0, "air_temp": 1.0}]
    hist = sh.update_history(hist, sh.KEEP_S + 1.0, sh.read_values(env()))
    assert len(hist) == 1 and hist[0]["t"] == sh.KEEP_S + 1.0


def test_runs_as_indi_allsky_runs_it(tmp_path, monkeypatch):
    """A bare environment like indi-allsky's: only DATA_JSON and the sensor values."""
    monkeypatch.setattr(sh, "STATE_FILE", tmp_path / "state.json")
    out = tmp_path / "data.json"
    e = env(air_rh=96, air_dew=1.2, ir_delta=-1.1) | {"DATA_JSON": str(out)}
    script = Path(sh.__file__)
    code = f"import sys; sys.path.insert(0, {str(script.parent)!r}); import status_hook as s; " \
           f"from pathlib import Path; s.STATE_FILE = Path({str(tmp_path / 'state.json')!r}); sys.exit(s.main())"
    r = subprocess.run([sys.executable, "-c", code], env=e, capture_output=True, text=True, timeout=10)
    assert r.returncode == 0, r.stderr
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data == {"custom_1": "CLOUDY  FOG?", "custom_2": "none in 15 min", "custom_3": ""}
    state = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))
    assert len(state["history"]) == 1
