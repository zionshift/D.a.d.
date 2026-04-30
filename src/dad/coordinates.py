"""Coordinate transforms, sidereal time, and rise/set/transit (Meeus, Ch. 13–15)."""

from __future__ import annotations

import math

from .julian import j2000, normalize_deg


def apparent_sidereal_time(jd: float) -> float:
    """Greenwich apparent sidereal time (degrees) at the given JD (Meeus Ch. 12)."""
    T = j2000(jd)
    # Mean sidereal time at Greenwich midnight
    theta0 = (
        280.46061837
        + 360.98564736629 * (jd - 2451545.0)
        + 0.000387933 * T**2
        - T**3 / 38710000
    )
    # Nutation in longitude (Ω, rough)
    omega = normalize_deg(125.04452 - 1934.136261 * T)
    L_sun = normalize_deg(280.4665 + 36000.7698 * T)
    L_moon = normalize_deg(218.3165 + 481267.8813 * T)
    delta_psi = (
        -17.20 / 3600 * math.sin(math.radians(omega))
        - 1.32 / 3600 * math.sin(math.radians(2 * L_sun))
        - 0.23 / 3600 * math.sin(math.radians(2 * L_moon))
        + 0.21 / 3600 * math.sin(math.radians(2 * omega))
    )
    # Obliquity
    epsilon = (
        23
        + 26 / 60
        + 21.448 / 3600
        - (46.8150 / 3600) * T
        - (0.00059 / 3600) * T**2
        + (0.001813 / 3600) * T**3
        + 0.00256 * math.cos(math.radians(omega))
    )
    # Equation of the equinoxes
    eq_eq = delta_psi * math.cos(math.radians(epsilon))
    return normalize_deg(theta0 + eq_eq)


def local_sidereal_time(jd: float, lon: float) -> float:
    """Local apparent sidereal time (degrees) for observer at longitude *lon* (degrees E)."""
    return normalize_deg(apparent_sidereal_time(jd) + lon)


def equatorial_to_horizontal(
    ra: float, dec: float, lst: float, lat: float
) -> tuple[float, float]:
    """Convert equatorial (RA, Dec) to horizontal (azimuth, altitude).

    Parameters
    ----------
    ra   : right ascension (degrees)
    dec  : declination (degrees)
    lst  : local sidereal time (degrees)
    lat  : observer latitude (degrees)

    Returns
    -------
    (azimuth, altitude) in degrees.
    Azimuth is measured from North through East (0–360).
    """
    H = math.radians(lst - ra)  # hour angle
    dec_r = math.radians(dec)
    lat_r = math.radians(lat)

    alt = math.asin(
        math.sin(lat_r) * math.sin(dec_r)
        + math.cos(lat_r) * math.cos(dec_r) * math.cos(H)
    )
    az = math.atan2(
        math.sin(H),
        math.cos(H) * math.sin(lat_r) - math.tan(dec_r) * math.cos(lat_r),
    )
    az_deg = normalize_deg(math.degrees(az) + 180)  # N=0
    return az_deg, math.degrees(alt)


def rise_set_transit(
    ra: float,
    dec: float,
    jd: float,
    lat: float,
    lon: float,
    h0: float = -0.5667,
) -> dict[str, float | None]:
    """Compute rise, transit, and set times (Meeus Ch. 15).

    Parameters
    ----------
    ra, dec : equatorial coordinates of the body (degrees), assumed fixed for the day.
    jd      : Julian Day Number of the *date* (integer part, i.e. 0h UT).
    lat, lon: observer latitude and longitude (degrees; E positive).
    h0      : standard altitude (degrees).
                -0.5667 for stars/planets, -0.8333 for Sun, +0.125 for Moon.

    Returns
    -------
    dict with keys 'rise', 'transit', 'set' – each a fractional UT day (0–1),
    or None if the body is circumpolar or never rises.
    """
    lat_r = math.radians(lat)
    dec_r = math.radians(dec)
    h0_r = math.radians(h0)

    cos_H0 = (math.sin(h0_r) - math.sin(lat_r) * math.sin(dec_r)) / (
        math.cos(lat_r) * math.cos(dec_r)
    )

    if cos_H0 < -1:
        # Circumpolar – never sets
        return {"rise": None, "transit": None, "set": None, "circumpolar": True}
    if cos_H0 > 1:
        # Never rises
        return {"rise": None, "transit": None, "set": None, "circumpolar": False}

    H0 = math.degrees(math.acos(cos_H0))

    # Greenwich sidereal time at 0h UT
    theta0 = apparent_sidereal_time(jd)

    # Approximate transit, rise, set in fraction of day
    m0 = normalize_deg(ra - lon - theta0) / 360.0
    m1 = m0 - H0 / 360.0
    m2 = m0 + H0 / 360.0

    def _refine(m: float, target_alt: float | None = None) -> float:
        # Local sidereal time at fraction m
        theta = normalize_deg(theta0 + 360.985647 * m)
        H_deg = theta + lon - ra
        H_r = math.radians(H_deg)
        alt = math.degrees(
            math.asin(
                math.sin(lat_r) * math.sin(dec_r)
                + math.cos(lat_r) * math.cos(dec_r) * math.cos(H_r)
            )
        )
        if target_alt is None:
            # Transit: minimise |H|
            Hn = normalize_deg(H_deg + 180) - 180  # -180..180
            return m - Hn / 360
        else:
            return m + (alt - target_alt) / (
                360
                * math.cos(dec_r)
                * math.cos(lat_r)
                * math.sin(H_r)
            )

    m0 = _refine(m0 % 1, None)
    m1 = _refine(m1 % 1, math.degrees(h0_r))
    m2 = _refine(m2 % 1, math.degrees(h0_r))

    return {
        "rise": m1 % 1,
        "transit": m0 % 1,
        "set": m2 % 1,
        "circumpolar": False,
    }


def hours_to_hms(frac_day: float) -> str:
    """Convert fractional day (0–1) to 'HH:MM' UTC string."""
    total_minutes = round(frac_day * 1440)
    h = (total_minutes // 60) % 24
    m = total_minutes % 60
    return f"{h:02d}:{m:02d}"


def deg_to_hms(degrees: float) -> str:
    """Convert degrees of right ascension to 'HHh MMm SSs' string."""
    h = degrees / 15
    hh = int(h)
    mm = int((h - hh) * 60)
    ss = round(((h - hh) * 60 - mm) * 60)
    if ss == 60:
        mm += 1
        ss = 0
    return f"{hh:02d}h {mm:02d}m {ss:02d}s"


def deg_to_dms(degrees: float) -> str:
    """Convert degrees to '+DD° MM′ SS″' string."""
    sign = "+" if degrees >= 0 else "-"
    d = abs(degrees)
    dd = int(d)
    mm = int((d - dd) * 60)
    ss = round(((d - dd) * 60 - mm) * 60)
    if ss == 60:
        mm += 1
        ss = 0
    return f"{sign}{dd:02d}° {mm:02d}′ {ss:02d}″"
