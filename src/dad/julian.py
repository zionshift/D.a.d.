"""Julian date and time utilities (Meeus, Ch. 7)."""

from __future__ import annotations

import math
from datetime import datetime, timezone


def calendar_to_jd(year: int, month: int, day: float) -> float:
    """Convert a Gregorian calendar date to Julian Day Number."""
    if month <= 2:
        year -= 1
        month += 12
    A = int(year / 100)
    B = 2 - A + int(A / 4)
    return (
        int(365.25 * (year + 4716))
        + int(30.6001 * (month + 1))
        + day
        + B
        - 1524.5
    )


def datetime_to_jd(dt: datetime) -> float:
    """Convert a datetime to Julian Day Number (UTC if naive)."""
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    day = (
        dt.day
        + dt.hour / 24.0
        + dt.minute / 1440.0
        + (dt.second + dt.microsecond / 1_000_000) / 86400.0
    )
    return calendar_to_jd(dt.year, dt.month, day)


def jd_to_calendar(jd: float) -> tuple[int, int, float]:
    """Convert Julian Day Number to (year, month, fractional day)."""
    jd = jd + 0.5
    Z = int(jd)
    F = jd - Z
    if Z < 2299161:
        A = Z
    else:
        alpha = int((Z - 1867216.25) / 36524.25)
        A = Z + 1 + alpha - int(alpha / 4)
    B = A + 1524
    C = int((B - 122.1) / 365.25)
    D = int(365.25 * C)
    E = int((B - D) / 30.6001)
    day = B - D - int(30.6001 * E) + F
    month = E - 1 if E < 14 else E - 13
    year = C - 4716 if month > 2 else C - 4715
    return year, month, day


def j2000(jd: float) -> float:
    """Julian centuries since J2000.0 (TT)."""
    return (jd - 2451545.0) / 36525.0


def normalize_deg(angle: float) -> float:
    """Reduce angle to [0, 360)."""
    return angle % 360.0


def normalize_rad(angle: float) -> float:
    """Reduce angle to [0, 2π)."""
    return angle % (2 * math.pi)
