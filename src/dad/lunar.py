"""Lunar position and phase (Meeus, Astronomical Algorithms, Ch. 47 & 48)."""

from __future__ import annotations

import math

from .julian import j2000, normalize_deg

# Table 47.a – Periodic terms for longitude (Σl, 0.001") and distance (Σr, 0.001 km)
# Columns: D, M, M', F, Σl, Σr
_LONGITUDE_DISTANCE_TERMS = [
    ( 0,  0,  1,  0,  6288774, -20905355),
    ( 2,  0, -1,  0,  1274027,  -3699111),
    ( 2,  0,  0,  0,   658314,  -2955968),
    ( 0,  0,  2,  0,   213618,   -569925),
    ( 0,  1,  0,  0,  -185116,    488880),
    ( 0,  0,  0,  2,  -114332,     -3149),
    ( 2,  0, -2,  0,    58793,    246158),
    ( 2, -1, -1,  0,    57066,   -152138),
    ( 2,  0,  1,  0,    53322,   -170733),
    ( 2, -1,  0,  0,    45758,   -204586),
    ( 0,  1, -1,  0,   -40923,   -129620),
    ( 1,  0,  0,  0,   -34720,    108743),
    ( 0,  1,  1,  0,   -30383,    104755),
    ( 2,  0,  0, -2,    15327,     10321),
    ( 0,  0,  1,  2,   -12528,         0),
    ( 0,  0,  1, -2,    10980,     79661),
    ( 4,  0, -1,  0,    10675,    -34782),
    ( 0,  0,  3,  0,    10034,    -23210),
    ( 4,  0, -2,  0,     8548,    -21636),
    ( 0, -1,  1,  0,    -7888,     24208),
    ( 2,  1, -1,  0,    -6766,     30824),
    ( 1,  0, -1,  0,    -5163,     -8379),
    ( 2,  1,  0,  0,     4987,    -16675),
    ( 2, -1,  1,  0,     4036,    -12831),
    ( 2,  0,  2,  0,     3994,    -10445),
    ( 4,  0,  0,  0,     3861,    -11650),
    ( 2,  0, -3,  0,     3665,     14403),
    ( 0,  1, -2,  0,    -2689,     -7003),
    ( 2,  0, -1,  2,    -2602,         0),
    ( 2, -1, -2,  0,     2390,     10056),
    ( 1,  0,  1,  0,    -2348,      6322),
    ( 2, -2,  0,  0,     2236,     -9884),
    ( 0,  1,  2,  0,    -2120,      5751),
    ( 0,  2,  0,  0,    -2069,         0),
    ( 2, -2, -1,  0,     2048,     -4950),
    ( 2,  0,  1, -2,    -1773,      4130),
    ( 2,  0,  0,  2,    -1595,         0),
    ( 4, -1, -1,  0,     1215,     -3958),
    ( 0,  0,  2,  2,    -1110,         0),
    ( 3,  0, -1,  0,     -892,      3258),
    ( 2,  1,  1,  0,     -810,      2616),
    ( 4, -1, -2,  0,      759,     -1897),
    ( 0,  2, -1,  0,     -713,     -2117),
    ( 2,  2, -1,  0,     -700,      2354),
    ( 2,  1, -2,  0,      691,         0),
    ( 2, -1,  0, -2,      596,         0),
    ( 4,  0,  1,  0,      549,     -1423),
    ( 0,  0,  4,  0,      537,     -1117),
    ( 4, -1,  0,  0,      520,     -1571),
    ( 1, -1,  0,  0,     -487,     -1739),
    ( 2,  1,  0, -2,     -399,         0),
    ( 0,  0,  2, -2,     -381,     -4421),
    ( 1,  1,  1,  0,      351,         0),
    ( 3,  0, -2,  0,     -340,         0),
    ( 4,  0, -3,  0,      330,         0),
    ( 2, -1,  2,  0,      327,         0),
    ( 0,  2,  1,  0,     -323,      1165),
    ( 1,  1, -1,  0,      299,         0),
    ( 2,  0,  3,  0,      294,         0),
    ( 2,  0, -1, -2,        0,      8752),
]

# Table 47.b – Periodic terms for latitude (Σb, 0.001")
# Columns: D, M, M', F, Σb
_LATITUDE_TERMS = [
    ( 0,  0,  0,  1,  5128122),
    ( 0,  0,  1,  1,   280602),
    ( 0,  0,  1, -1,   277693),
    ( 2,  0,  0, -1,   173237),
    ( 2,  0, -1,  1,    55413),
    ( 2,  0, -1, -1,    46271),
    ( 2,  0,  0,  1,    32573),
    ( 0,  0,  2,  1,    17198),
    ( 2,  0,  1, -1,     9266),
    ( 0,  0,  2, -1,     8822),
    ( 2, -1,  0, -1,     8216),
    ( 2,  0, -2, -1,     4324),
    ( 2,  0,  1,  1,     4200),
    ( 2,  1,  0, -1,    -3359),
    ( 2, -1, -1,  1,     2463),
    ( 2, -1,  0,  1,     2211),
    ( 2, -1, -1, -1,     2065),
    ( 0,  1, -1, -1,    -1870),
    ( 4,  0, -1, -1,     1828),
    ( 0,  1,  0,  1,    -1794),
    ( 0,  0,  0,  3,    -1749),
    ( 0,  1, -1,  1,    -1565),
    ( 1,  0,  0,  1,    -1491),
    ( 0,  1,  1,  1,    -1475),
    ( 0,  1,  1, -1,    -1410),
    ( 0,  1,  0, -1,    -1344),
    ( 1,  0,  0, -1,    -1335),
    ( 0,  0,  3,  1,     1107),
    ( 4,  0,  0, -1,     1021),
    ( 4,  0, -1,  1,      833),
    ( 0,  0,  1, -3,      777),
    ( 4,  0, -2,  1,      671),
    ( 2,  0,  0, -3,      607),
    ( 2,  0,  2, -1,      596),
    ( 2, -1,  1, -1,      491),
    ( 2,  0, -2,  1,     -451),
    ( 0,  0,  3, -1,      439),
    ( 2,  0,  2,  1,      422),
    ( 2,  0, -3, -1,      421),
    ( 2,  1, -1,  1,     -366),
    ( 2,  1,  0,  1,     -351),
    ( 4,  0,  0,  1,      331),
    ( 2, -1,  1,  1,      315),
    ( 2, -2,  0, -1,      302),
    ( 0,  0,  1,  3,     -283),
    ( 2,  1,  1, -1,     -229),
    ( 1,  1,  0, -1,      223),
    ( 1,  1,  0,  1,      223),
    ( 0,  1, -2, -1,     -220),
    ( 2,  1, -1, -1,     -220),
    ( 1,  0,  1,  1,     -185),
    ( 2, -1, -2, -1,      181),
    ( 0,  1,  2,  1,     -177),
    ( 4,  0, -2, -1,      176),
    ( 4, -1, -1, -1,      166),
    ( 1,  0,  1, -1,     -164),
    ( 4,  0,  1, -1,      132),
    ( 1,  0, -1, -1,     -119),
    ( 4, -1,  0, -1,      115),
    ( 2, -2,  0,  1,      107),
]

_PHASE_NAMES = [
    "New Moon",
    "Waxing Crescent",
    "First Quarter",
    "Waxing Gibbous",
    "Full Moon",
    "Waning Gibbous",
    "Last Quarter",
    "Waning Crescent",
]


def lunar_position(jd: float) -> dict:
    """Return the Moon's geocentric equatorial position and phase.

    Returns a dict with keys:
        ra            – right ascension (degrees, 0–360)
        dec           – declination (degrees)
        distance      – geocentric distance (km)
        longitude     – geocentric ecliptic longitude (degrees)
        latitude      – geocentric ecliptic latitude (degrees)
        phase_angle   – elongation from Sun (degrees, 0–360)
        illumination  – illuminated fraction (0–1)
        phase_name    – e.g. "Waxing Crescent"
    """
    T = j2000(jd)

    # Fundamental arguments (Meeus 47.1, degrees)
    Lprime = normalize_deg(
        218.3164477
        + 481267.88123421 * T
        - 0.0015786 * T**2
        + T**3 / 538841
        - T**4 / 65194000
    )
    D = normalize_deg(
        297.8501921
        + 445267.1114034 * T
        - 0.0018819 * T**2
        + T**3 / 545868
        - T**4 / 113065000
    )
    M = normalize_deg(
        357.5291092
        + 35999.0502909 * T
        - 0.0001536 * T**2
        + T**3 / 24490000
    )
    Mprime = normalize_deg(
        134.9633964
        + 477198.8675055 * T
        + 0.0087414 * T**2
        + T**3 / 69699
        - T**4 / 14712000
    )
    F = normalize_deg(
        93.2720950
        + 483202.0175233 * T
        - 0.0036539 * T**2
        - T**3 / 3526000
        + T**4 / 863310000
    )

    # Additional arguments
    A1 = normalize_deg(119.75 + 131.849 * T)
    A2 = normalize_deg(53.09 + 479264.290 * T)
    A3 = normalize_deg(313.45 + 481266.484 * T)

    E = 1 - 0.002516 * T - 0.0000074 * T**2  # eccentricity correction

    D_r = math.radians(D)
    M_r = math.radians(M)
    Mp_r = math.radians(Mprime)
    F_r = math.radians(F)

    # Sum longitude and distance terms
    sigma_l = 0.0
    sigma_r = 0.0
    for dD, dM, dMp, dF, sl, sr in _LONGITUDE_DISTANCE_TERMS:
        arg = dD * D_r + dM * M_r + dMp * Mp_r + dF * F_r
        e_factor = E ** abs(dM)
        sigma_l += e_factor * sl * math.sin(arg)
        sigma_r += e_factor * sr * math.cos(arg)

    # Sum latitude terms
    sigma_b = 0.0
    for dD, dM, dMp, dF, sb in _LATITUDE_TERMS:
        arg = dD * D_r + dM * M_r + dMp * Mp_r + dF * F_r
        e_factor = E ** abs(dM)
        sigma_b += e_factor * sb * math.sin(arg)

    # Additive corrections
    sigma_l += (
        3958 * math.sin(math.radians(A1))
        + 1962 * math.sin(math.radians(Lprime - F))
        + 318 * math.sin(math.radians(A2))
    )
    sigma_b += (
        -2235 * math.sin(math.radians(Lprime))
        + 382 * math.sin(math.radians(A3))
        + 175 * math.sin(math.radians(A1 - F))
        + 175 * math.sin(math.radians(A1 + F))
        + 127 * math.sin(math.radians(Lprime - Mprime))
        - 115 * math.sin(math.radians(Lprime + Mprime))
    )

    lam = normalize_deg(Lprime + sigma_l / 1_000_000)
    beta = sigma_b / 1_000_000  # degrees
    delta = 385000.56 + sigma_r / 1000  # km

    # Convert to equatorial (need Sun's obliquity)
    omega = normalize_deg(125.04452 - 1934.136261 * T)
    epsilon0 = (
        23
        + 26 / 60
        + 21.448 / 3600
        - (46.8150 / 3600) * T
        - (0.00059 / 3600) * T**2
        + (0.001813 / 3600) * T**3
    )
    epsilon = epsilon0 + 0.00256 * math.cos(math.radians(omega))
    epsilon_rad = math.radians(epsilon)

    lam_rad = math.radians(lam)
    beta_rad = math.radians(beta)

    ra = normalize_deg(
        math.degrees(
            math.atan2(
                math.sin(lam_rad) * math.cos(epsilon_rad)
                - math.tan(beta_rad) * math.sin(epsilon_rad),
                math.cos(lam_rad),
            )
        )
    )
    dec = math.degrees(
        math.asin(
            math.sin(beta_rad) * math.cos(epsilon_rad)
            + math.cos(beta_rad) * math.sin(epsilon_rad) * math.sin(lam_rad)
        )
    )

    # Phase: elongation of Moon from Sun
    # Sun's mean longitude (rough, for phase only)
    L_sun = normalize_deg(280.46646 + 36000.76983 * T)
    M_sun = normalize_deg(357.52911 + 35999.05029 * T)
    C_sun = 1.914602 * math.sin(math.radians(M_sun))
    sun_lon = normalize_deg(L_sun + C_sun)

    phase_angle = normalize_deg(lam - sun_lon)  # 0 = new, 180 = full

    # Illuminated fraction (Meeus 48.5)
    i_phase = math.radians(phase_angle)
    illumination = (1 - math.cos(i_phase)) / 2

    # Map angle to phase name (8 phases, 45° each)
    phase_idx = int((phase_angle + 22.5) / 45) % 8
    phase_name = _PHASE_NAMES[phase_idx]

    return {
        "ra": ra,
        "dec": dec,
        "distance": delta,
        "longitude": lam,
        "latitude": beta,
        "phase_angle": phase_angle,
        "illumination": illumination,
        "phase_name": phase_name,
    }
