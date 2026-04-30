"""Command-line interface for D.a.d. (Daily Astronomical Data)."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone

from .ephemeris import Ephemeris, ObserverLocation
from .planets import PLANETS


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="dad",
        description="Daily Astronomical Data – Sun, Moon, and planet ephemeris.",
    )
    parser.add_argument(
        "--lat",
        type=float,
        default=51.4778,
        metavar="DEG",
        help="Observer latitude in decimal degrees, N positive (default: 51.4778)",
    )
    parser.add_argument(
        "--lon",
        type=float,
        default=-0.0014,
        metavar="DEG",
        help="Observer longitude in decimal degrees, E positive (default: -0.0014)",
    )
    parser.add_argument(
        "--location",
        default="",
        metavar="NAME",
        help="Optional location label (e.g. 'London')",
    )
    parser.add_argument(
        "--date",
        default=None,
        metavar="YYYY-MM-DD",
        help="UTC date (default: today)",
    )
    parser.add_argument(
        "--time",
        default=None,
        metavar="HH:MM",
        help="UTC time (default: current time)",
    )
    parser.add_argument(
        "--bodies",
        default=None,
        metavar="BODY",
        nargs="+",
        help=(
            "Bodies to include (default: all). Choices: sun moon "
            + " ".join(PLANETS)
        ),
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output machine-readable JSON",
    )
    return parser.parse_args(argv)


def _build_datetime(date_str: str | None, time_str: str | None) -> datetime:
    now = datetime.now(timezone.utc)
    if date_str is None and time_str is None:
        return now

    if date_str:
        try:
            date_part = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            sys.exit(f"Invalid date '{date_str}'. Expected YYYY-MM-DD.")
    else:
        date_part = now.date()

    if time_str:
        try:
            time_part = datetime.strptime(time_str, "%H:%M").time()
        except ValueError:
            sys.exit(f"Invalid time '{time_str}'. Expected HH:MM.")
    else:
        time_part = now.timetz()

    return datetime(
        date_part.year,
        date_part.month,
        date_part.day,
        time_part.hour,
        time_part.minute,
        tzinfo=timezone.utc,
    )


def _to_json(result) -> str:
    import json

    def _body_dict(bp):
        d = {
            "ra_deg": bp.ra,
            "dec_deg": bp.dec,
            "ra_hms": bp.ra_hms,
            "dec_dms": bp.dec_dms,
            "distance": bp.distance,
            "distance_unit": bp.distance_unit,
            "azimuth_deg": bp.azimuth,
            "altitude_deg": bp.altitude,
            "rise_utc": bp.rise,
            "transit_utc": bp.transit,
            "set_utc": bp.set,
            "circumpolar": bp.circumpolar,
        }
        d.update(bp.extra)
        return d

    out = {
        "datetime_utc": result.dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "location": {
            "name": result.location.name,
            "lat": result.location.lat,
            "lon": result.location.lon,
        },
        "sun": _body_dict(result.sun),
        "moon": _body_dict(result.moon),
        "planets": {k: _body_dict(v) for k, v in result.planets.items()},
    }
    return json.dumps(out, indent=2)


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)

    location = ObserverLocation(lat=args.lat, lon=args.lon, name=args.location)
    dt = _build_datetime(args.date, args.time)

    eph = Ephemeris(location)
    result = eph.compute(dt=dt, bodies=args.bodies)

    if args.json:
        print(_to_json(result))
    else:
        print(result)
