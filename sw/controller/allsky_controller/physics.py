"""Dew point and sun altitude. Pure functions, no dependencies."""

from __future__ import annotations

import math
from datetime import datetime, timezone

# Magnus formula constants (Sonntag 1990), valid -45..60 °C over water.
_A, _B = 17.62, 243.12


def dew_point(temp_c: float, rh_pct: float) -> float:
    """Dew point in °C. NaN in → NaN out; RH is clamped to 0.1..100 %."""
    if math.isnan(temp_c) or math.isnan(rh_pct):
        return math.nan
    rh = min(max(rh_pct, 0.1), 100.0)
    g = math.log(rh / 100.0) + _A * temp_c / (_B + temp_c)
    return _B * g / (_A - g)


def sqm_from_lux(lux: float) -> float:
    """Approximate sky brightness in mag/arcsec² from illuminance (the formula AllskyTeam's allsky_light uses:
    mag = log10(lux / 108000) / -0.4). A rough estimate, not a calibrated SQM. NaN for lux <= 0 or NaN."""
    if math.isnan(lux) or lux <= 0:
        return math.nan
    return math.log10(lux / 108000.0) / -0.4


def sun_altitude(when: datetime, lat_deg: float, lon_deg: float) -> float:
    """Apparent-ish solar elevation in degrees (NOAA approximation, about 0.1° accuracy, no refraction).
    `when` must be timezone-aware; east longitude is positive."""
    if when.tzinfo is None:
        raise ValueError("when must be timezone-aware")
    t = when.astimezone(timezone.utc)
    day = t.timetuple().tm_yday
    hour = t.hour + t.minute / 60 + t.second / 3600
    gamma = 2 * math.pi / 365 * (day - 1 + (hour - 12) / 24)
    eqtime = 229.18 * (0.000075 + 0.001868 * math.cos(gamma) - 0.032077 * math.sin(gamma)
                       - 0.014615 * math.cos(2 * gamma) - 0.040849 * math.sin(2 * gamma))
    decl = (0.006918 - 0.399912 * math.cos(gamma) + 0.070257 * math.sin(gamma)
            - 0.006758 * math.cos(2 * gamma) + 0.000907 * math.sin(2 * gamma)
            - 0.002697 * math.cos(3 * gamma) + 0.00148 * math.sin(3 * gamma))
    tst = hour * 60 + eqtime + 4 * lon_deg  # true solar time, minutes
    ha = math.radians(tst / 4 - 180)
    lat = math.radians(lat_deg)
    cos_zen = math.sin(lat) * math.sin(decl) + math.cos(lat) * math.cos(decl) * math.cos(ha)
    return 90 - math.degrees(math.acos(max(-1.0, min(1.0, cos_zen))))
