import math
from datetime import datetime, timezone

import pytest

from allsky_controller import config
from allsky_controller.heartbeat import Heartbeat
from allsky_controller.hw import FakeBoard
from allsky_controller.mqttlink import fmt, parse_command
from allsky_controller.physics import dew_point, sun_altitude
from allsky_controller.policy import Inputs, Override, State, decide
from allsky_controller.sensors import (LightningEvent, as3935_decode, crc8, mlx_decode, sht30_decode,
                                       smbus_pec, tsl_lux, tsl_next_gain)
from allsky_controller.service import LIGHTNING_WINDOW_S, SENSOR_KEYS, Controller, Sensors

NAN = math.nan


def cfg(**over):
    c = config.load(None)
    for sec, vals in over.items():
        c[sec].update(vals)
    return c


def inp(now=0.0, sun=-20.0, t=NAN, dew=NAN, cpu=50.0, rpm=NAN, ov=None, air_t=NAN, air_dew=NAN):
    return Inputs(now, sun, t, dew, cpu, rpm, ov or {}, air_t, air_dew)


# ---------- physics ----------

def test_dew_point_reference():
    assert dew_point(20.0, 50.0) == pytest.approx(9.26, abs=0.05)
    assert dew_point(10.0, 100.0) == pytest.approx(10.0, abs=0.01)
    assert math.isnan(dew_point(NAN, 50.0))


def test_sqm_from_lux():
    from allsky_controller.physics import sqm_from_lux
    assert sqm_from_lux(108000.0) == pytest.approx(0.0)
    assert sqm_from_lux(0.001) == pytest.approx(20.08, abs=0.01)
    assert sqm_from_lux(0.0001) == pytest.approx(22.58, abs=0.01)  # a dark site
    assert math.isnan(sqm_from_lux(0.0)) and math.isnan(sqm_from_lux(NAN))


def test_sun_altitude_site():
    lat, lon = 51.48, 0.0
    noon = sun_altitude(datetime(2026, 6, 21, 12, 2, tzinfo=timezone.utc), lat, lon)
    midnight = sun_altitude(datetime(2026, 6, 22, 0, 2, tzinfo=timezone.utc), lat, lon)
    assert noon == pytest.approx(90 - lat + 23.44, abs=0.5)
    assert midnight == pytest.approx(-(90 - lat - 23.44), abs=0.5)
    with pytest.raises(ValueError):
        sun_altitude(datetime(2026, 6, 21), lat, lon)


# ---------- sensors ----------

def test_sht30_crc_and_decode():
    assert crc8(bytes([0xBE, 0xEF])) == 0x92  # Sensirion datasheet example
    raw = bytes([0x66, 0x66, crc8(b"\x66\x66"), 0x80, 0x00, crc8(b"\x80\x00")])
    t, rh = sht30_decode(raw)
    assert t == pytest.approx(-45 + 175 * 0x6666 / 65535)
    assert rh == pytest.approx(50.0, abs=0.01)
    with pytest.raises(ValueError):
        sht30_decode(raw[:5] + b"\x00")


def test_tsl_lux_and_gain():
    assert tsl_lux(0, 0, 3, 1) == 0.0
    assert math.isnan(tsl_lux(65535, 10, 0, 1))
    assert tsl_lux(1000, 100, 1, 1) == pytest.approx((900 * 0.9) / (200 * 25 / 408))
    assert tsl_next_gain(60000, 2, 1) == 1  # near saturation: down
    assert tsl_next_gain(50, 2, 1) == 3  # weak: up
    assert tsl_next_gain(50, 3, 1) == 3  # already max
    assert tsl_next_gain(5000, 2, 1) == 2


def test_mlx_pec_and_decode():
    # MLX90614 datasheet SMBus example: SA 0x5A, Tobj1 read, data 0x3AD2, PEC 0x30
    assert smbus_pec(bytes([0xB4, 0x07, 0xB5, 0xD2, 0x3A])) == 0x30
    assert mlx_decode(0x5A, 0x07, bytes([0xD2, 0x3A, 0x30])) == pytest.approx(0x3AD2 * 0.02 - 273.15)
    with pytest.raises(ValueError):
        mlx_decode(0x5A, 0x07, bytes([0xD2, 0x3A, 0x31]))  # bad PEC
    err = bytes([0x00, 0x80])
    with pytest.raises(ValueError):
        mlx_decode(0x5A, 0x07, err + bytes([smbus_pec(bytes([0xB4, 0x07, 0xB5]) + err)]))  # error flag


def test_as3935_decode():
    assert as3935_decode(0x00, b"\0\0\0", 0x3F).kind is None
    assert as3935_decode(0x04, b"\0\0\0", 0x3F).kind == "disturber"
    assert as3935_decode(0x01, b"\0\0\0", 0x3F).kind == "noise"
    ev = as3935_decode(0xC8, bytes([0x34, 0x12, 0xE1]), 0xCC)  # LCO_FDIV bits and unused bits ignored
    assert (ev.kind, ev.distance_km, ev.energy) == ("lightning", 12.0, 0x011234)
    assert as3935_decode(0x08, b"\0\0\0", 0x3F).distance_km is None  # strike, out of range


class FakeDev:
    def __init__(self, *vals):
        self.vals = list(vals)

    def read(self):
        v = self.vals.pop(0)
        if isinstance(v, Exception):
            raise v
        return v

    def close(self):
        pass


def test_sensors_ir_and_lightning_window():
    t = [0.0]
    s = Sensors(cfg(), clock=lambda: t[0])
    s._open = lambda name: s._dev[name]  # never open real devices
    s._dev = {"dome": FakeDev(*[(20.0, 50.0)] * 6), "air": FakeDev(*[(10.0, 80.0)] * 6),
              "light": FakeDev(*[type("R", (), {"lux": 0.1})()] * 6),
              "ir": FakeDev((-25.0, 12.0), *[OSError("nack")] * 5),
              "lightning": FakeDev(LightningEvent("lightning", 14.0), LightningEvent("disturber"),
                                   LightningEvent("lightning", None), LightningEvent(None),
                                   LightningEvent(None), LightningEvent(None))}
    s._drop = lambda name: None
    v = s.read_all()
    assert (v["ir_sky"], v["ir_ambient"]) == (-25.0, 12.0)
    assert (v["lightning_count"], v["lightning_km"]) == (1.0, 14.0)
    t[0] = 10
    v = s.read_all()  # disturber: no strike; ir fails once, keeps the last value
    assert (v["lightning_count"], v["lightning_km"], v["ir_sky"]) == (1.0, 14.0, -25.0)
    t[0] = 20
    v = s.read_all()  # strike out of range: counted, distance unknown
    assert v["lightning_count"] == 2.0 and math.isnan(v["lightning_km"]) and v["ir_sky"] == -25.0
    t[0] = 5 + LIGHTNING_WINDOW_S
    v = s.read_all()  # first strike left the window; third ir failure in a row: NaN
    assert v["lightning_count"] == 1.0 and math.isnan(v["ir_sky"]) and math.isnan(v["ir_ambient"])
    t[0] = 30 + LIGHTNING_WINDOW_S
    v = s.read_all()
    assert v["lightning_count"] == 0.0 and math.isnan(v["lightning_km"])


# ---------- policy ----------

def test_heater_disabled_by_default():
    out, _ = decide(cfg(), inp(t=5.0, dew=4.9), State())
    assert out.heater_duty == 0.0 and out.sources["heater"] == "disabled"


def test_heater_dew_ramp_fallback_override():
    c = cfg(heater={"enabled": True, "fallback_duty": 30.0})
    duty = lambda t, dew, **k: decide(c, inp(t=t, dew=dew, **k), State())[0].heater_duty
    assert duty(10.0, 4.0) == 0.0  # margin 6 K
    assert duty(10.0, 7.0) == 50.0  # margin 3 K: halfway between 5 and 1
    assert duty(10.0, 9.5) == 100.0
    assert duty(NAN, NAN) == 30.0  # invalid sensor → fallback
    ov = {"heater": Override(80.0, expires=100.0)}
    assert duty(10.0, 4.0, now=50.0, ov=ov) == 80.0
    assert duty(10.0, 4.0, now=100.0, ov=ov) == 0.0  # expired


def test_heater_follows_the_outside_air_margin_closed_loop_on_the_dome():
    c = cfg(heater={"enabled": True})
    dec = lambda **k: decide(c, inp(**k), State())[0]
    # Foggy night (outside 1.7 / dew 1.2, margin 0.5 K): full demand, limited by the dome air's lift above 1.2
    out = dec(t=16.5, dew=3.3, air_t=1.7, air_dew=1.2)  # lift 15.3 K: warm enough already
    assert out.heater_duty == 0.0 and out.sources["heater"] == "dome_lift"
    assert dec(t=9.2, dew=3.3, air_t=1.7, air_dew=1.2).heater_duty == 50.0  # lift 8 K: halfway between 10 and 6
    assert dec(t=5.0, dew=3.3, air_t=1.7, air_dew=1.2).heater_duty == 100.0  # lift 3.8 K
    out = dec(t=10.0, dew=7.0, air_t=10.0, air_dew=2.0)  # dome margin 3 K, air 8 K → the dome asks for more
    assert out.heater_duty == 50.0 and out.sources["heater"] == "dew_dome"
    out = dec(air_t=10.0, air_dew=7.0)  # dome sensor invalid: the air margin alone, open loop
    assert out.heater_duty == 50.0 and out.sources["heater"] == "dew_air"
    assert dec(t=20.0, dew=5.0, air_t=10.0, air_dew=2.0).heater_duty == 0.0


def test_fan_cpu_hysteresis_and_dew():
    c = cfg()
    out, st = decide(c, inp(cpu=66.0), State())
    assert out.fan_on and out.sources["fan"] == "cpu"
    out, st = decide(c, inp(cpu=60.0), st)
    assert out.fan_on and out.sources["fan"] == "hold"
    out, st = decide(c, inp(cpu=57.0), st)
    assert not out.fan_on
    out, _ = decide(c, inp(cpu=40.0, t=5.0, dew=3.0), State())  # dew margin 2 K < 3 K
    assert out.fan_on and out.sources["fan"] == "dew"


def test_fan_override_and_no_rpm_alarm():
    c = cfg()
    ov = {"fan": Override(True, expires=1000.0)}
    st = State()
    out, st = decide(c, inp(now=0.0, ov=ov, rpm=0.0), st)
    assert out.fan_on and "fan_no_rpm" not in out.alarms  # spin-up grace
    out, st = decide(c, inp(now=11.0, ov=ov, rpm=0.0), st)
    assert "fan_no_rpm" in out.alarms
    out, st = decide(c, inp(now=12.0, ov=ov, rpm=2500.0), st)
    assert "fan_no_rpm" not in out.alarms


def test_cover_sun_hysteresis_and_override():
    c = cfg()
    out, st = decide(c, inp(sun=-10.0), State())
    assert out.cover == "open"
    out, st = decide(c, inp(sun=-2.8), st)  # above -3 but inside hysteresis
    assert out.cover == "open"
    out, st = decide(c, inp(sun=-2.4), st)
    assert out.cover == "closed"
    out, st = decide(c, inp(sun=-3.2), st)
    assert out.cover == "closed"
    out, st = decide(c, inp(sun=-3.6), st)
    assert out.cover == "open"
    out, _ = decide(c, inp(sun=10.0, ov={"cover": Override("open", 5.0)}), st)
    assert out.cover == "open" and out.sources["cover"] == "override"
    out, _ = decide(c, inp(sun=NAN), State())
    assert out.cover == "closed"
    out, _ = decide(cfg(cover={"enabled": False}), inp(), State())
    assert out.cover is None


# ---------- heartbeat ----------

def test_heartbeat_only_while_alive():
    t = [0.0]
    levels = []
    hb = Heartbeat(levels.append, hz=4, alive_timeout_s=1.5, clock=lambda: t[0])
    hb.step()
    assert levels == [] and not hb.running  # never ticked: no edges
    hb.tick()
    for _ in range(4):
        hb.step()
    assert levels == [True, False, True, False] and hb.running
    hb.step()  # level True now
    t[0] = 2.0  # loop stopped ticking
    hb.step()
    assert levels[-1] is False and not hb.running
    n = len(levels)
    hb.step()
    hb.step()
    assert len(levels) == n  # no more edges


# ---------- MQTT commands ----------

def test_parse_command():
    c = cfg()
    o = parse_command("heater", b'{"value": 40, "ttl_s": 60}', 10.0, c)
    assert o.value == 40.0 and o.expires == 70.0
    assert parse_command("fan", b'{"value": "on"}', 0.0, c).value is True
    assert parse_command("fan", b'{"value": "on"}', 0.0, c).expires == 900.0
    assert parse_command("cover", b'{"value": "closed"}', 0.0, c).value == "closed"
    assert parse_command("cover", b'{"value": null}', 0.0, c) is None
    for name, payload in (("heater", b'{"value": 150}'), ("heater", b'{"value": true}'),
                          ("fan", b'{"value": 1}'), ("cover", b'{"value": "ajar"}'),
                          ("heater", b'{"value": 10, "ttl_s": 0}'), ("heater", b'{"value": 10, "ttl_s": 1e9}'),
                          ("heater", b"nope"), ("servo", b'{"value": 1}')):
        with pytest.raises(ValueError):
            parse_command(name, payload, 0.0, c)
    assert fmt(NAN) == "nan" and fmt(1.23456) == "1.235"


# ---------- controller with fake hardware ----------

class FakeSensors:
    def __init__(self, **vals):
        self.v = {k: NAN for k in SENSOR_KEYS} | vals

    def snapshot(self):
        return dict(self.v)


def make_ctl(c=None, **vals):
    t = [100.0]
    c = c or cfg()
    board = FakeBoard()
    board.cpu = 45.0
    ctl = Controller(c, board, None, FakeSensors(**vals), clock=lambda: t[0],
                     utcnow=lambda: datetime(2026, 11, 10, 22, 0, tzinfo=timezone.utc))  # night
    return ctl, board, t


def test_controller_cover_waits_for_heartbeat_then_stops_pulses():
    ctl, board, t = make_ctl()
    ctl.step()
    assert board.servo_us is None  # heartbeat not running yet: no 5 V for the servo
    ctl.hb.step()
    assert ctl.hb.running
    t[0] += 1
    ctl.step()
    assert board.servo_us == ctl.cfg["cover"]["open_us"]
    t[0] += 2
    ctl.step()
    assert board.servo_us is None  # pulses stopped after drive_s


def test_controller_failed_output_skips_tick():
    ctl, board, t = make_ctl()
    ctl.step()
    tick = ctl.hb._last_tick

    def boom(_):
        raise OSError("pwm gone")
    board.set_heater = boom
    t[0] += 1
    with pytest.raises(OSError):
        ctl.step()
    assert ctl.hb._last_tick == tick  # not ticked → heartbeat will stop


def test_dashboard_files_history_and_reload(tmp_path):
    import json as _json
    from allsky_controller.dashboard import Dashboard
    c = cfg(dashboard={"dir": str(tmp_path), "history_hours": 1, "history_period_s": 60})
    wall = [1_000_000.0]
    ctl, board, t = make_ctl(c, dome_temp=10.0, dome_dew=6.0, sky_lux=0.001)
    ctl.dashboard = Dashboard(c, wall=lambda: wall[0])
    for _ in range(3):  # three publishes 70 s apart → three history points
        ctl._next_pub = 0
        ctl.step()
        wall[0] += 70
        t[0] += 70
    state = _json.loads((tmp_path / "state.json").read_text())
    assert state["dew_margin"] == 4.0 and state["sky_sqm"] == pytest.approx(20.08, abs=0.01)
    assert state["sensors"]["air_temp"] is None  # NaN → null, valid JSON
    hist = _json.loads((tmp_path / "history.json").read_text())
    assert len(hist["points"]) == 3 and hist["points"][0]["dm"] == 4.0
    wall[0] += 3600  # an hour later: the old points fall out after reload + next update
    d2 = Dashboard(c, wall=lambda: wall[0])
    d2.update(state)
    assert len(_json.loads((tmp_path / "history.json").read_text())["points"]) == 1


def test_events_from_indi_db(tmp_path):
    import sqlite3
    from allsky_controller.events import read_events
    db = tmp_path / "indi.sqlite"
    con = sqlite3.connect(db)
    con.execute("create table image (filename text, createDate text, detections int, sqm real, stars int)")
    con.execute("create table keogram (filename text, dayDate text, night int, createDate text)")
    con.executemany("insert into image values (?,?,?,?,?)", [
        ("ccd_x/exposures/a.jpg", "2026-11-11 00:10:00.000000", 2, 1500.0, 300),
        ("ccd_x/exposures/b.jpg", "2026-11-11 00:20:00.000000", 0, 1500.0, 310),
        ("ccd_x/exposures/old.jpg", "2026-11-09 00:10:00.000000", 1, 1500.0, 300)])
    con.execute("insert into keogram values ('ccd_x/timelapse/k.jpg', '2026-11-10', 1, '2026-11-11 06:30:00.0')")
    con.commit()
    con.close()
    (tmp_path / "images" / "ccd_x").mkdir(parents=True)
    (tmp_path / "images" / "ccd_x" / "realtime_keogram.jpg").write_bytes(b"jpg")
    ev = read_events(str(db), str(tmp_path / "images"), "/indi-allsky/images", datetime(2026, 11, 11, 1, 0))
    assert ev["detections_24h"] == {"frames": 1, "lines": 2}  # the old one is outside 24 h
    assert ev["detections"][0]["url"] == "/indi-allsky/images/ccd_x/exposures/a.jpg"
    assert ev["keograms"][0] == {"url": "/indi-allsky/images/ccd_x/timelapse/k.jpg", "date": "2026-11-10",
                                 "night": True, "created": "2026-11-11 06:30:00"}
    assert ev["realtime_keogram"]["url"] == "/indi-allsky/images/ccd_x/realtime_keogram.jpg"


def test_archive_from_indi_db(tmp_path):
    import sqlite3
    from allsky_controller.archive import read_archive
    db = tmp_path / "indi.sqlite"
    con = sqlite3.connect(db)
    con.execute("create table video (filename text, thumbnail_uuid text, createDate text, dayDate text, night int, "
                "success int, frames int, framerate real)")
    con.execute("create table keogram (filename text, thumbnail_uuid text, createDate text, dayDate text, night int, "
                "success int, frames int)")
    con.execute("create table thumbnail (uuid text, filename text)")
    con.executemany("insert into video values (?,?,?,?,?,?,?,?)", [
        ("ccd_x/t/n10.mp4", None, "2026-11-11 06:30:00", "2026-11-10", 1, 1, 3000, 25.0),
        ("ccd_x/t/d11.mp4", None, "2026-11-11 17:00:00", "2026-11-11", 0, 1, 2000, 25.0),
        ("ccd_x/t/gone.mp4", None, "2026-11-01 06:30:00", "2026-10-31", 1, 1, 3000, 25.0),  # expired from disk
        ("ccd_x/t/fail.mp4", None, "2026-11-09 06:30:00", "2026-11-08", 1, 0, 0, 25.0)])  # failed
    con.execute("insert into keogram values ('ccd_x/t/k10.jpg', 'u1', '2026-11-11 06:30:00', '2026-11-10', 1, 1, 3000)")
    con.execute("insert into thumbnail values ('u1', 'ccd_x/t/thumbnails/u1.jpg')")
    con.commit()
    con.close()
    img = tmp_path / "images"
    for f in ("n10.mp4", "d11.mp4", "fail.mp4", "k10.jpg", "thumbnails/u1.jpg"):
        (img / "ccd_x" / "t" / f).parent.mkdir(parents=True, exist_ok=True)
        (img / "ccd_x" / "t" / f).write_bytes(b"x" * 10)
    ar = read_archive(str(db), str(img), "/indi-allsky/images")
    s = ar["sessions"]
    assert [(x["date"], x["night"]) for x in s] == [("2026-11-11", False), ("2026-11-10", True)]
    assert s[1]["timelapse"] == {"url": "/indi-allsky/images/ccd_x/t/n10.mp4", "size": 10,
                                 "created": "2026-11-11 06:30:00", "frames": 3000, "duration_s": 120.0}
    assert s[1]["keogram"]["thumb"] == "/indi-allsky/images/ccd_x/t/thumbnails/u1.jpg"
    assert "keogram" not in s[0]  # startrail tables missing: skipped, no error


def test_example_config_loads():
    from pathlib import Path
    c = config.load(Path(__file__).parent.parent / "deploy" / "config.example.toml")
    assert c["heater"]["enabled"] is True and c["cover"]["open_us"] == 1000


def test_config_rejects_unknown_key(tmp_path):
    p = tmp_path / "c.toml"
    p.write_text("[heater]\nenabeld = true\n")
    with pytest.raises(KeyError):
        config.load(p)
    p.write_text("[heater]\nenabled = true\n")
    assert config.load(p)["heater"]["enabled"] is True
