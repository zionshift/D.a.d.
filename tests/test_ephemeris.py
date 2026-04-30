"""Tests for the D.a.d. ephemeris package.

Reference values come from Meeus, *Astronomical Algorithms* (2nd ed., 1998)
and cross-checked against published online ephemeris tools.
"""

import math
from datetime import datetime, timezone

import pytest

from dad.julian import calendar_to_jd, datetime_to_jd, jd_to_calendar, j2000, normalize_deg
from dad.solar import solar_position
from dad.lunar import lunar_position
from dad.planets import planet_position
from dad.coordinates import (
    apparent_sidereal_time,
    equatorial_to_horizontal,
    rise_set_transit,
    deg_to_hms,
    deg_to_dms,
)
from dad.ephemeris import Ephemeris, ObserverLocation


# ---------------------------------------------------------------------------
# julian.py
# ---------------------------------------------------------------------------

class TestJulian:
    def test_calendar_to_jd_known(self):
        # Meeus Example 7.a – 1957 Oct 4.81 = JD 2436116.31
        jd = calendar_to_jd(1957, 10, 4.81)
        assert abs(jd - 2436116.31) < 0.01

    def test_calendar_to_jd_j2000(self):
        # J2000.0 = 2000 Jan 1.5 = JD 2451545.0
        jd = calendar_to_jd(2000, 1, 1.5)
        assert abs(jd - 2451545.0) < 1e-6

    def test_calendar_to_jd_before_gregorian(self):
        # 1582 Oct 15 should still work (first Gregorian day)
        jd = calendar_to_jd(1582, 10, 15)
        assert jd > 0

    def test_jd_to_calendar_roundtrip(self):
        jd = calendar_to_jd(2023, 6, 21.5)
        year, month, day = jd_to_calendar(jd)
        assert year == 2023
        assert month == 6
        assert abs(day - 21.5) < 1e-4

    def test_datetime_to_jd(self):
        dt = datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        jd = datetime_to_jd(dt)
        assert abs(jd - 2451545.0) < 1e-5

    def test_j2000_at_epoch(self):
        jd = calendar_to_jd(2000, 1, 1.5)
        T = j2000(jd)
        assert abs(T) < 1e-10

    def test_normalize_deg(self):
        assert normalize_deg(370) == pytest.approx(10.0)
        assert normalize_deg(-10) == pytest.approx(350.0)
        assert normalize_deg(0) == pytest.approx(0.0)
        assert normalize_deg(360) == pytest.approx(0.0)


# ---------------------------------------------------------------------------
# solar.py
# ---------------------------------------------------------------------------

class TestSolar:
    # Meeus Example 25.a – 1992 October 13, 0h TD = JD 2448908.5
    # L0 (mean longitude) = 201.807°; apparent ecliptic longitude λ ≈ 199.909°
    # R = 0.99766 AU, apparent RA = 198.38°, Dec = -7.785°
    JD = 2448908.5  # 1992 Oct 13.0 TD

    def test_solar_longitude(self):
        pos = solar_position(self.JD)
        # Apparent ecliptic longitude (differs from mean L0 by equation of center)
        assert abs(pos["longitude"] - 199.909) < 0.05

    def test_solar_distance(self):
        pos = solar_position(self.JD)
        assert abs(pos["distance"] - 0.99766) < 0.001

    def test_solar_ra_dec(self):
        pos = solar_position(self.JD)
        # RA = 198.381°, Dec = -7.785° (Meeus Example 25.a)
        assert abs(pos["ra"] - 198.381) < 0.01
        assert abs(pos["dec"] - (-7.785)) < 0.01

    def test_solar_keys(self):
        pos = solar_position(self.JD)
        for key in ("ra", "dec", "distance", "longitude", "latitude", "epsilon"):
            assert key in pos


# ---------------------------------------------------------------------------
# lunar.py
# ---------------------------------------------------------------------------

class TestLunar:
    # Meeus Example 47.a – 1992 April 12, 0h TD
    # Expected: longitude ~ 133.167°, latitude ~ -3.229°, distance ~ 368409 km
    JD = 2448724.5

    def test_lunar_longitude(self):
        pos = lunar_position(self.JD)
        assert abs(pos["longitude"] - 133.167) < 0.5

    def test_lunar_latitude(self):
        pos = lunar_position(self.JD)
        assert abs(pos["latitude"] - (-3.229)) < 0.3

    def test_lunar_distance(self):
        pos = lunar_position(self.JD)
        assert abs(pos["distance"] - 368409.7) < 500

    def test_lunar_phase_new_moon(self):
        # 2024 Jan 11 – new moon (elongation near 0)
        jd = calendar_to_jd(2024, 1, 11)
        pos = lunar_position(jd)
        assert pos["phase_name"] == "New Moon"
        assert pos["illumination"] < 0.05

    def test_lunar_phase_full_moon(self):
        # 2024 Jan 25 – full moon (elongation near 180)
        jd = calendar_to_jd(2024, 1, 25)
        pos = lunar_position(jd)
        assert pos["phase_name"] == "Full Moon"
        assert pos["illumination"] > 0.95

    def test_lunar_keys(self):
        pos = lunar_position(self.JD)
        for key in ("ra", "dec", "distance", "longitude", "latitude",
                    "phase_angle", "illumination", "phase_name"):
            assert key in pos


# ---------------------------------------------------------------------------
# planets.py
# ---------------------------------------------------------------------------

class TestPlanets:
    def test_invalid_planet(self):
        with pytest.raises(ValueError, match="Unknown planet"):
            planet_position("pluto", 2451545.0)

    def test_mars_keys(self):
        pos = planet_position("mars", 2451545.0)
        for key in ("ra", "dec", "distance", "longitude", "latitude"):
            assert key in pos

    def test_all_planets_return(self):
        from dad.planets import PLANETS
        jd = 2451545.0
        for p in PLANETS:
            pos = planet_position(p, jd)
            assert 0 <= pos["ra"] < 360
            assert -90 <= pos["dec"] <= 90
            assert pos["distance"] > 0

    def test_venus_j2000_distance(self):
        # At J2000.0 Venus–Earth distance should be ~1.1–1.7 AU
        pos = planet_position("venus", 2451545.0)
        assert 0.3 < pos["distance"] < 2.0

    def test_jupiter_j2000_ra_range(self):
        pos = planet_position("jupiter", 2451545.0)
        assert 0 <= pos["ra"] < 360


# ---------------------------------------------------------------------------
# coordinates.py
# ---------------------------------------------------------------------------

class TestCoordinates:
    def test_apparent_sidereal_time(self):
        # Meeus Example 12.a – 1987 Apr 10, 0h UT
        # Expected GAST ~ 197.693°
        jd = calendar_to_jd(1987, 4, 10)
        gast = apparent_sidereal_time(jd)
        assert abs(gast - 197.693) < 0.5

    def test_equatorial_to_horizontal_zenith(self):
        # A body at the zenith: ra == lst, dec == lat
        lat = 45.0
        lst = 90.0
        ra = 90.0
        dec = 45.0
        az, alt = equatorial_to_horizontal(ra, dec, lst, lat)
        assert abs(alt - 90.0) < 0.5

    def test_equatorial_to_horizontal_north(self):
        # Hour angle = 0 (on meridian), dec = 0, lat = 0 → altitude = 90 - lat... but lat=0, dec=0
        # At equator, body on meridian with dec=0 is at zenith → alt=90
        az, alt = equatorial_to_horizontal(ra=0, dec=0, lst=0, lat=0)
        assert abs(alt - 90.0) < 0.5

    def test_rise_set_transit_structure(self):
        jd = calendar_to_jd(2024, 6, 21)
        rst = rise_set_transit(ra=90.0, dec=23.5, jd=jd, lat=51.5, lon=-0.1)
        assert "rise" in rst
        assert "transit" in rst
        assert "set" in rst

    def test_circumpolar_body(self):
        # Polaris (dec ~ 89.3) from high latitude (80N) → circumpolar
        rst = rise_set_transit(
            ra=37.95, dec=89.26,
            jd=calendar_to_jd(2024, 1, 1),
            lat=80.0, lon=0.0,
        )
        assert rst["circumpolar"] is True

    def test_never_rises(self):
        # Southern object (dec ~ -89) from high northern latitude (80N) → never rises
        rst = rise_set_transit(
            ra=37.95, dec=-89.0,
            jd=calendar_to_jd(2024, 1, 1),
            lat=80.0, lon=0.0,
        )
        assert rst["rise"] is None
        assert rst["circumpolar"] is False

    def test_deg_to_hms(self):
        # 0° = 00h 00m 00s
        assert deg_to_hms(0) == "00h 00m 00s"
        # 180° = 12h 00m 00s
        assert deg_to_hms(180) == "12h 00m 00s"
        # 15° = 01h 00m 00s
        assert deg_to_hms(15) == "01h 00m 00s"

    def test_deg_to_dms(self):
        assert deg_to_dms(0) == "+00° 00′ 00″"
        assert deg_to_dms(-90) == "-90° 00′ 00″"
        assert deg_to_dms(45.5) == "+45° 30′ 00″"


# ---------------------------------------------------------------------------
# ephemeris.py (integration)
# ---------------------------------------------------------------------------

class TestEphemeris:
    LONDON = ObserverLocation(lat=51.4778, lon=-0.0014, name="Greenwich")

    def test_compute_returns_result(self):
        from dad.ephemeris import EphemerisResult
        eph = Ephemeris(self.LONDON)
        dt = datetime(2024, 3, 20, 12, 0, tzinfo=timezone.utc)
        result = eph.compute(dt=dt)
        assert isinstance(result, EphemerisResult)

    def test_sun_present(self):
        eph = Ephemeris(self.LONDON)
        result = eph.compute(dt=datetime(2024, 6, 21, 12, 0, tzinfo=timezone.utc))
        assert result.sun.name == "Sun"
        assert 0 <= result.sun.ra < 360
        assert -90 <= result.sun.dec <= 90

    def test_moon_phase_info(self):
        eph = Ephemeris(self.LONDON)
        result = eph.compute(dt=datetime(2024, 1, 25, 12, 0, tzinfo=timezone.utc))
        assert result.moon.extra.get("Phase") == "Full Moon"

    def test_planets_included(self):
        eph = Ephemeris(self.LONDON)
        result = eph.compute(dt=datetime(2024, 6, 21, 12, 0, tzinfo=timezone.utc))
        from dad.planets import PLANETS
        for p in PLANETS:
            assert p in result.planets

    def test_bodies_filter(self):
        eph = Ephemeris(self.LONDON)
        result = eph.compute(
            dt=datetime(2024, 6, 21, 12, 0, tzinfo=timezone.utc),
            bodies=["sun", "mars"],
        )
        assert "mars" in result.planets
        assert "jupiter" not in result.planets

    def test_str_output(self):
        eph = Ephemeris(self.LONDON)
        result = eph.compute(dt=datetime(2024, 6, 21, 12, 0, tzinfo=timezone.utc))
        text = str(result)
        assert "D.a.d. Ephemeris" in text
        assert "Sun" in text
        assert "Moon" in text

    def test_defaults_to_now(self):
        eph = Ephemeris(self.LONDON)
        result = eph.compute()
        # Just check it ran without error and returned sensible values
        assert result.sun.distance > 0
        assert result.moon.distance > 0

    def test_southern_hemisphere(self):
        sydney = ObserverLocation(lat=-33.87, lon=151.21, name="Sydney")
        eph = Ephemeris(sydney)
        result = eph.compute(dt=datetime(2024, 6, 21, 12, 0, tzinfo=timezone.utc))
        # Sun should be in northern sky from Sydney in June (low altitude or below horizon at noon UTC)
        assert result.sun.distance > 0

    def test_json_output(self):
        import json
        from dad.cli import _to_json
        eph = Ephemeris(self.LONDON)
        result = eph.compute(dt=datetime(2024, 6, 21, 12, 0, tzinfo=timezone.utc))
        data = json.loads(_to_json(result))
        assert "sun" in data
        assert "moon" in data
        assert "planets" in data
        assert data["sun"]["ra_deg"] == pytest.approx(result.sun.ra)
