"""High-level ephemeris API for D.a.d."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from .julian import datetime_to_jd, jd_to_calendar
from .solar import solar_position
from .lunar import lunar_position
from .planets import planet_position, PLANETS
from .coordinates import (
    local_sidereal_time,
    equatorial_to_horizontal,
    rise_set_transit,
    hours_to_hms,
    deg_to_hms,
    deg_to_dms,
)


@dataclass(frozen=True)
class ObserverLocation:
    """Geographic location of the observer.

    Parameters
    ----------
    lat : float
        Latitude in decimal degrees (N positive).
    lon : float
        Longitude in decimal degrees (E positive).
    name : str, optional
        Human-readable label.
    """

    lat: float
    lon: float
    name: str = ""


@dataclass
class BodyPosition:
    """Position and visibility data for a single celestial body."""

    name: str
    ra: float
    dec: float
    ra_hms: str
    dec_dms: str
    distance: float
    distance_unit: str
    azimuth: float
    altitude: float
    rise: Optional[str]
    transit: Optional[str]
    set: Optional[str]
    circumpolar: bool
    extra: dict = field(default_factory=dict)

    def __str__(self) -> str:
        lines = [
            f"{self.name}",
            f"  RA:       {self.ra_hms}  ({self.ra:.4f}°)",
            f"  Dec:      {self.dec_dms}  ({self.dec:.4f}°)",
            f"  Distance: {self.distance:.4f} {self.distance_unit}",
            f"  Azimuth:  {self.azimuth:.2f}°",
            f"  Altitude: {self.altitude:.2f}°",
        ]
        if self.circumpolar:
            lines.append("  Visibility: circumpolar")
        elif self.rise is None:
            lines.append("  Visibility: never rises")
        else:
            lines.append(
                f"  Rise: {self.rise} UTC  |  Transit: {self.transit} UTC  |  Set: {self.set} UTC"
            )
        for k, v in self.extra.items():
            lines.append(f"  {k}: {v}")
        return "\n".join(lines)


@dataclass
class EphemerisResult:
    """Full ephemeris for a given moment and location."""

    dt: datetime
    location: ObserverLocation
    sun: BodyPosition
    moon: BodyPosition
    planets: dict[str, BodyPosition]

    def __str__(self) -> str:
        dt_str = self.dt.strftime("%Y-%m-%d %H:%M UTC")
        loc_str = (
            f"{self.location.name} " if self.location.name else ""
        ) + f"({self.location.lat:+.4f}°, {self.location.lon:+.4f}°)"
        parts = [
            f"=== D.a.d. Ephemeris ===",
            f"Date/Time : {dt_str}",
            f"Location  : {loc_str}",
            "",
            str(self.sun),
            "",
            str(self.moon),
        ]
        for p in self.planets.values():
            parts.extend(["", str(p)])
        return "\n".join(parts)


class Ephemeris:
    """Compute ephemeris data for the Sun, Moon, and planets.

    Parameters
    ----------
    location : ObserverLocation
        Observer's geographic location.
    """

    def __init__(self, location: ObserverLocation) -> None:
        self.location = location

    def compute(
        self,
        dt: datetime | None = None,
        bodies: list[str] | None = None,
    ) -> EphemerisResult:
        """Compute positions for the given UTC datetime.

        Parameters
        ----------
        dt : datetime, optional
            UTC datetime; defaults to now.
        bodies : list[str], optional
            Which bodies to include.  Defaults to all: ``["sun", "moon"] +
            planets``.  Use ``["sun", "moon", "mars"]`` to restrict output.

        Returns
        -------
        EphemerisResult
        """
        if dt is None:
            dt = datetime.now(timezone.utc)
        if dt.tzinfo is not None:
            dt = dt.astimezone(timezone.utc).replace(tzinfo=None)

        if bodies is None:
            bodies = ["sun", "moon"] + PLANETS

        bodies_lower = [b.lower() for b in bodies]
        jd = datetime_to_jd(dt)
        # JD at 0h UT for rise/set (strip fractional day)
        year, month, day = jd_to_calendar(jd)
        jd0 = datetime_to_jd(
            datetime(int(year), int(month), int(day), 0, 0, 0)
        )

        lat = self.location.lat
        lon = self.location.lon
        lst = local_sidereal_time(jd, lon)

        def _build(
            name: str,
            ra: float,
            dec: float,
            distance: float,
            dist_unit: str,
            h0: float,
            extra: dict,
        ) -> BodyPosition:
            az, alt = equatorial_to_horizontal(ra, dec, lst, lat)
            rst = rise_set_transit(ra, dec, jd0, lat, lon, h0)
            circ = rst.get("circumpolar", False)
            return BodyPosition(
                name=name,
                ra=ra,
                dec=dec,
                ra_hms=deg_to_hms(ra),
                dec_dms=deg_to_dms(dec),
                distance=distance,
                distance_unit=dist_unit,
                azimuth=az,
                altitude=alt,
                rise=hours_to_hms(rst["rise"]) if rst["rise"] is not None else None,
                transit=hours_to_hms(rst["transit"]) if rst["transit"] is not None else None,
                set=hours_to_hms(rst["set"]) if rst["set"] is not None else None,
                circumpolar=circ,
                extra=extra,
            )

        # --- Sun ---
        sol = solar_position(jd)
        sun_pos = _build(
            "Sun",
            sol["ra"],
            sol["dec"],
            sol["distance"],
            "AU",
            -0.8333,
            {"Ecliptic lon": f"{sol['longitude']:.4f}°"},
        )

        # --- Moon ---
        lun = lunar_position(jd)
        moon_pos = _build(
            "Moon",
            lun["ra"],
            lun["dec"],
            lun["distance"],
            "km",
            0.125,
            {
                "Phase": lun["phase_name"],
                "Illumination": f"{lun['illumination']*100:.1f}%",
            },
        )

        # --- Planets ---
        planet_positions: dict[str, BodyPosition] = {}
        for pname in PLANETS:
            if pname not in bodies_lower:
                continue
            pos = planet_position(pname, jd)
            planet_positions[pname] = _build(
                pname.capitalize(),
                pos["ra"],
                pos["dec"],
                pos["distance"],
                "AU",
                -0.5667,
                {"Ecliptic lon": f"{pos['longitude']:.4f}°"},
            )

        # Filter sun/moon if not requested
        if "sun" not in bodies_lower:
            sun_pos = _build("Sun (skipped)", 0, 0, 0, "AU", -0.8333, {})
        if "moon" not in bodies_lower:
            moon_pos = _build("Moon (skipped)", 0, 0, 0, "km", 0.125, {})

        return EphemerisResult(
            dt=dt,
            location=self.location,
            sun=sun_pos,
            moon=moon_pos,
            planets=planet_positions,
        )
