"""Fabrique de fichiers Open-Meteo fictifs : un vrai donne un lieu précis."""

from collections.abc import Sequence
from io import BytesIO

# Description d'un lieu en plein océan, telle qu'Open-Meteo l'écrit.
PLACE = [
    "latitude,longitude,elevation,utc_offset_seconds,timezone,timezone_abbreviation",
    "0.0,0.0,0.0,0,GMT,GMT",
]


def make_weather_file(titles: Sequence[str], *lines: Sequence[str]) -> BytesIO:
    """Reçoit les titres sans celui de la date, et les cases telles quelles."""
    table = [",".join(line) for line in (["time", *titles], *lines)]
    return BytesIO("\n".join([*PLACE, "", *table, ""]).encode())
