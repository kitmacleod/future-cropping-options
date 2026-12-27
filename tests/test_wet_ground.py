"""Counting wet days, and turning them into ratings."""

import numpy as np
import pytest

from cropping_options.rules import load_soils
from cropping_options.wet_ground import count_wet_days, load_wet_ground_table

TABLE = load_wet_ground_table()
SOILS = load_soils()


def grade(soil: str, wet_days: float) -> str:
    return TABLE.grade_for(SOILS[soil].texture_group, SOILS[soil].coarse_subsoil, wet_days)


# Read from Tables 13 and 6 of the 1988 guidelines, not from our copy of them.
@pytest.mark.parametrize(
    ("soil", "wet_days", "expected"),
    [
        ("light", 90, "1"),
        ("light", 188, "1"),
        ("light", 218, "2"),
        ("light", 260, "3b"),
        ("medium", 90, "1"),
        ("medium", 140, "2"),
        ("medium", 188, "3a"),
        ("medium", 218, "3a"),
        ("medium", 230, "3b"),
        ("heavy", 90, "3a"),
        ("heavy", 149, "3b"),
        ("heavy", 188, "3b"),
        ("heavy", 218, "4"),
        ("heavy", 230, "4"),
    ],
)
def test_land_grades(soil, wet_days, expected):
    assert grade(soil, wet_days) == expected


@pytest.mark.parametrize(
    ("wet_days", "expected"), [(100, "3a"), (100.4, "3a"), (101, "3b"), (200, "3b"), (201, "4")]
)
def test_the_last_day_of_a_band_belongs_to_it(wet_days, expected):
    assert grade("heavy", wet_days) == expected


def test_wetter_ground_and_heavier_soil_never_help():
    order = ["1", "2", "3a", "3b", "4"]
    for soil in SOILS:
        grades = [order.index(grade(soil, days)) for days in range(0, 366)]
        assert grades == sorted(grades)
    for days in range(0, 366):
        grades = [order.index(grade(soil, days)) for soil in ("light", "medium", "heavy")]
        assert grades == sorted(grades)


def year(evaporation: list[float], rain: list[float]) -> np.ndarray:
    return count_wet_days(np.array([evaporation]), np.array([rain]), 100, 0.5)[0]


def test_ground_is_wet_all_year_if_it_always_rains_more_than_it_dries():
    assert year([10] * 12, [50] * 12).sum() == 365


def test_ground_is_never_wet_if_it_never_rains():
    assert year([31] * 12, [0] * 12).sum() == 0


def test_one_dry_month_takes_as_long_again_to_refill():
    # June dries the soil by 1 mm a day to 30 mm short. July refills it by 1 mm a
    # day, so it is full again on day 30 and stays full on day 31.
    evaporation, rain = [0.0] * 12, [31.0] * 12
    evaporation[5], rain[5] = 30, 0
    wet = year(evaporation, rain)
    assert wet[5] == 0
    assert wet[6] == 2
    assert wet[7] == 31


def test_grass_slows_down_as_the_soil_dries():
    # 30 mm a day of thirst: free use to 50 mm, then slower, and never beyond 100 mm.
    evaporation, rain = [0.0] * 12, [0.0] * 12
    evaporation[0], rain[1] = 930, 28.25 * 3.4
    wet = year(evaporation, rain)
    # February adds 3.4 mm a day, 95 mm over 28 days: not enough to fill 100 mm.
    assert wet[1] == 0
    rain[1] = 28.25 * 3.7  # 3.7 mm a day fills 100 mm on day 28
    assert year(evaporation, rain)[1] == 1
