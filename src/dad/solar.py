"""Solar position using Meeus, Astronomical Algorithms, Ch. 25."""

from __future__ import annotations

import math

from .julian import j2000, normalize_deg


def solar_position(jd: float) -> dict:
    """Return the Sun's apparent geocentric equatorial position.

    Returns a dict with keys:
        ra        – right ascension (degrees, 0–360)
        dec       – declination (degrees)
        distance  – geocentric distance (AU)
        longitude – apparent ecliptic longitude (degrees)
        latitude  – ecliptic latitude (degrees, ~0)
        epsilon   – true obliquity of the ecliptic (degrees)
    """
    T = j2000(jd)

    # Geometric mean longitude (degrees)
    L0 = normalize_deg(280.46646 + 36000.76983 * T + 0.0003032 * T**2)

    # Mean anomaly (degrees)
    M = normalize_deg(357.52911 + 35999.05029 * T - 0.0001537 * T**2)
    M_rad = math.radians(M)

    # Equation of centre
    C = (
        (1.914602 - 0.004817 * T - 0.000014 * T**2) * math.sin(M_rad)
        + (0.019993 - 0.000101 * T) * math.sin(2 * M_rad)
        + 0.000289 * math.sin(3 * M_rad)
    )

    # Sun's true longitude and true anomaly
    sun_lon = L0 + C
    v = M + C
    v_rad = math.radians(v)

    # Eccentricity and radius vector (AU)
    e = 0.016708634 - 0.000042037 * T - 0.0000001267 * T**2
    R = 1.000001018 * (1 - e**2) / (1 + e * math.cos(v_rad))

    # Apparent longitude (nutation + aberration)
    omega = normalize_deg(125.04 - 1934.136 * T)
    omega_rad = math.radians(omega)
    lam = sun_lon - 0.00569 - 0.00478 * math.sin(omega_rad)
    lam_rad = math.radians(lam)

    # Obliquity of the ecliptic (Laskar, degrees)
    epsilon0 = (
        23
        + 26 / 60
        + 21.448 / 3600
        - (46.8150 / 3600) * T
        - (0.00059 / 3600) * T**2
        + (0.001813 / 3600) * T**3
    )
    epsilon = epsilon0 + 0.00256 * math.cos(omega_rad)
    epsilon_rad = math.radians(epsilon)

    # Apparent right ascension and declination
    ra = normalize_deg(
        math.degrees(
            math.atan2(
                math.cos(epsilon_rad) * math.sin(lam_rad),
                math.cos(lam_rad),
            )
        )
    )
    dec = math.degrees(math.asin(math.sin(epsilon_rad) * math.sin(lam_rad)))

    return {
        "ra": ra,
        "dec": dec,
        "distance": R,
        "longitude": normalize_deg(lam),
        "latitude": 0.0,
        "epsilon": epsilon,
    }
