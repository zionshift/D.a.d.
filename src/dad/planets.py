"""Heliocentric and geocentric planet positions (Meeus, Ch. 31–33).

Uses mean orbital elements at J2000.0 with century rates (Table 31.a).
Accuracy: ~1–2 arcminutes for inner planets, ~5–10 arcminutes for outer.
"""

from __future__ import annotations

import math

from .julian import j2000, normalize_deg

# fmt: off
# Each entry: (name, L0, L1, a0, a1, e0, e1, i0, i1, Omega0, Omega1, omega0, omega1)
# L  = mean longitude (deg)          rates per Julian century
# a  = semi-major axis (AU)
# e  = eccentricity
# i  = inclination (deg)
# Ω  = longitude of ascending node (deg)
# ω  = longitude of perihelion (deg)
_ORBITAL_ELEMENTS: dict[str, tuple] = {
    "mercury": (
        252.250906, 149474.0722491,
        0.387098310, 0.0,
        0.20563175, 0.000020406,
        7.004986, -0.0059516,
        48.330893, -0.1254229,
        77.456119, 0.1588643,
    ),
    "venus": (
        181.979801, 58519.2130302,
        0.723329820, 0.0,
        0.00677188, -0.000047766,
        3.394662, -0.0008568,
        76.679920, -0.2780080,
        131.563703, 0.0048746,
    ),
    "mars": (
        355.433000, 19141.6964471,
        1.523679342, 0.0,
        0.09336511, 0.000090718,
        1.849726, -0.0006011,
        49.558093, -0.2949846,
        336.060234, 0.4438898,
    ),
    "jupiter": (
        34.351519, 3036.3027748,
        5.202603209, 0.0000001913,
        0.04849485, 0.000163244,
        1.303270, -0.0054966,
        100.464441, 0.1766828,
        14.331309, 0.2155525,
    ),
    "saturn": (
        50.077444, 1223.5110686,
        9.537070732, -0.0000003125,
        0.05550825, -0.000346641,
        2.488878, -0.0037363,
        113.665524, -0.2566649,
        93.056787, 0.5665496,
    ),
    "uranus": (
        314.055005, 429.8640561,
        19.191263593, 0.000000156,
        0.04629590, -0.000027337,
        0.773196, 0.0007744,
        74.005957, 0.5211278,
        173.005159, 1.4863784,
    ),
    "neptune": (
        304.348665, 219.8833092,
        30.068963525, -0.000000173,
        0.00897641, 0.000006408,
        1.769952, -0.0093082,
        131.784057, 1.1022039,
        48.123691, 1.4262677,
    ),
}
# fmt: on

# Earth's elements (for geocentric conversion)
_EARTH = (
    100.466457, 36000.7698278,
    1.000001018, 0.0,
    0.01670862, -0.000042037,
    0.0, 0.0,
    0.0, 0.0,
    102.937348, 0.3225557,
)


def _solve_kepler(M_rad: float, e: float, tol: float = 1e-10) -> float:
    """Solve Kepler's equation M = E - e*sin(E) via Newton–Raphson."""
    E = M_rad
    for _ in range(50):
        dE = (M_rad - E + e * math.sin(E)) / (1 - e * math.cos(E))
        E += dE
        if abs(dE) < tol:
            break
    return E


def _heliocentric_xyz(elems: tuple, T: float) -> tuple[float, float, float]:
    """Compute heliocentric ecliptic rectangular coordinates (AU)."""
    L0, L1, a0, a1, e0, e1, i0, i1, Om0, Om1, w0, w1 = elems

    L = normalize_deg(L0 + L1 * T)
    a = a0 + a1 * T
    e = e0 + e1 * T
    i = math.radians(i0 + i1 * T)
    Om = math.radians(normalize_deg(Om0 + Om1 * T))
    w = math.radians(normalize_deg(w0 + w1 * T))  # longitude of perihelion

    M_deg = normalize_deg(L - math.degrees(w))
    M_rad = math.radians(M_deg)

    E = _solve_kepler(M_rad, e)
    v = 2 * math.atan2(
        math.sqrt(1 + e) * math.sin(E / 2),
        math.sqrt(1 - e) * math.cos(E / 2),
    )
    r = a * (1 - e * math.cos(E))

    # Argument of perihelion
    wp = w - Om  # ω = ϖ - Ω

    u = v + wp  # argument of latitude (v + argument of perihelion)
    x = r * (math.cos(Om) * math.cos(u) - math.sin(Om) * math.sin(u) * math.cos(i))
    y = r * (math.sin(Om) * math.cos(u) + math.cos(Om) * math.sin(u) * math.cos(i))
    z = r * math.sin(u) * math.sin(i)
    return x, y, z


def planet_position(name: str, jd: float) -> dict:
    """Return a planet's apparent geocentric equatorial position.

    Parameters
    ----------
    name : str
        Planet name (case-insensitive): mercury, venus, mars, jupiter,
        saturn, uranus, or neptune.
    jd : float
        Julian Day Number (TT).

    Returns
    -------
    dict with keys:
        ra         – right ascension (degrees, 0–360)
        dec        – declination (degrees)
        distance   – geocentric distance (AU)
        longitude  – geocentric ecliptic longitude (degrees)
        latitude   – geocentric ecliptic latitude (degrees)
    """
    name = name.lower()
    if name not in _ORBITAL_ELEMENTS:
        raise ValueError(
            f"Unknown planet '{name}'. Choose from: {', '.join(_ORBITAL_ELEMENTS)}"
        )

    T = j2000(jd)

    xp, yp, zp = _heliocentric_xyz(_ORBITAL_ELEMENTS[name], T)
    xe, ye, ze = _heliocentric_xyz(_EARTH, T)

    # Geocentric ecliptic rectangular
    X = xp - xe
    Y = yp - ye
    Z = zp - ze

    delta = math.sqrt(X**2 + Y**2 + Z**2)
    lam = normalize_deg(math.degrees(math.atan2(Y, X)))
    beta = math.degrees(math.atan2(Z, math.sqrt(X**2 + Y**2)))

    # Obliquity
    epsilon = (
        23
        + 26 / 60
        + 21.448 / 3600
        - (46.8150 / 3600) * T
        - (0.00059 / 3600) * T**2
        + (0.001813 / 3600) * T**3
    )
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

    return {
        "ra": ra,
        "dec": dec,
        "distance": delta,
        "longitude": lam,
        "latitude": beta,
    }


PLANETS = list(_ORBITAL_ELEMENTS.keys())
