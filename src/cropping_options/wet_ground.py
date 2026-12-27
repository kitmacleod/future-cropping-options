"""How long the soil stays full of water, and how far that limits farming.

"Wet days" are days a year when the soil holds all the water it can, so any more
rain leaves it soft and easily damaged. Soil scientists call them field capacity
days. The tables that turn them into ratings are in `rules/wet-ground.toml`.
"""

import tomllib
from bisect import bisect_left
from dataclasses import dataclass
from functools import cache

import numpy as np

from cropping_options.settings import DAYS_IN_MONTH, LOCATIONS, RULES_FOLDER
from cropping_options.water import evaporation_scaling, hargreaves_evaporation
from cropping_options.weather import Weather


@dataclass(frozen=True)
class WetGroundTable:
    """The published tables, as set out in `rules/wet-ground.toml`."""

    wetness_class: dict[str, list]
    grade: dict[str, list | dict[str, list[str]]]
    rating_for_grade: dict[str, str]
    grass_holds_mm: float
    grows_freely_until_used: float

    def class_for(self, coarse_subsoil: bool, wet_days: float) -> int:
        """Wetness class: 1 is well drained, 3 is wet for long spells."""
        band = bisect_left(self.wetness_class["up_to_wet_days"], round(wet_days))
        return self.wetness_class["coarse_subsoil" if coarse_subsoil else "other_subsoil"][band]

    def grade_for(self, texture_group: str, coarse_subsoil: bool, wet_days: float) -> str:
        """Land grade, from "1" (best) to "4"."""
        wetness_class = self.class_for(coarse_subsoil, wet_days)
        band = bisect_left(self.grade["up_to_wet_days"], round(wet_days))
        return self.grade[texture_group][str(wetness_class)][band]

    def rating(self, texture_group: str, coarse_subsoil: bool, wet_days: float) -> str:
        return self.rating_for_grade[self.grade_for(texture_group, coarse_subsoil, wet_days)]


@cache
def load_wet_ground_table() -> WetGroundTable:
    contents = tomllib.loads((RULES_FOLDER / "wet-ground.toml").read_text())
    return WetGroundTable(
        wetness_class=contents["wetness_class"],
        grade=contents["grade"],
        rating_for_grade=contents["rating"],
        grass_holds_mm=contents["grass"]["holds_mm"],
        grows_freely_until_used=contents["grass"]["grows_freely_until_used"],
    )


def count_wet_days(
    evaporation: np.ndarray, rain: np.ndarray, holds_mm: float, freely_until: float
) -> np.ndarray:
    """Days in each month when the soil under grass is full of water.

    Takes monthly totals in mm, one row per year, and spreads them evenly over
    the days. The soil starts full. Grass uses water freely until `freely_until`
    of what the soil holds is gone, then more and more slowly.
    """
    wet_days = np.zeros(rain.shape)
    used = 0.0  # mm of water missing from the soil
    for month in np.ndindex(rain.shape):
        days = DAYS_IN_MONTH[month[1]]
        thirst, daily_rain = evaporation[month] / days, rain[month] / days
        for _ in range(round(days)):
            slowing = min((holds_mm - used) / ((1 - freely_until) * holds_mm), 1)
            used = max(used + thirst * slowing - daily_rain, 0)
            wet_days[month] += used == 0
    return wet_days


def typical_wet_days(location: str, weather: Weather) -> float:
    """Wet days in a typical year: the middle value over the winters.

    Years run from July to June, so that no winter is cut in two.
    """
    latitude, _ = LOCATIONS[location]
    evaporation = hargreaves_evaporation(weather, latitude) * evaporation_scaling(location)
    table = load_wet_ground_table()
    by_month = count_wet_days(
        evaporation, weather.rain, table.grass_holds_mm, table.grows_freely_until_used
    )
    july_to_june = by_month.reshape(-1)[6:-6].reshape(-1, 12)
    return float(np.median(july_to_june.sum(axis=1)))
