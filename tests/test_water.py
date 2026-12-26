"""The evaporation formulas are tested against worked examples in the FAO guide
(Irrigation and Drainage Paper 56), so an error in our formulas would show."""

import numpy as np
import pytest

from cropping_options import water
from cropping_options.settings import DAYS_IN_MONTH
from cropping_options.weather import Weather

APRIL, JULY = 3, 6


def same_all_year(value: float) -> np.ndarray:
    return np.full((1, 12), value)


def test_hargreaves_matches_fao_example_20():
    """Lyon in July: 5.0 mm a day."""
    weather = Weather(same_all_year(26.6), same_all_year(14.8), same_all_year(0))
    per_day = water.hargreaves_evaporation(weather, latitude=45.72) / DAYS_IN_MONTH
    assert per_day[0, JULY] == pytest.approx(5.0, abs=0.05)


def test_penman_monteith_matches_fao_example_17():
    """Bangkok in April: 5.72 mm a day. We leave out heat stored in the soil."""
    weather = Weather(same_all_year(34.8), same_all_year(25.6), same_all_year(0))
    per_day = (
        water.penman_monteith_evaporation(
            weather,
            sunshine=same_all_year(22.65 / 0.0864),
            humidity=same_all_year(100 * 2.85 / 4.42),
            wind_at_10m=same_all_year(2 / 0.748),
            latitude=13.73,
        )
        / DAYS_IN_MONTH
    )
    assert per_day[0, APRIL] == pytest.approx(5.72, rel=0.02)


def test_shortage_builds_up_and_never_goes_below_zero():
    evaporation = np.array([[10, 10, 50, 50, 50, 10, 10, 10, 10, 10, 10, 10.0]])
    rain = np.array([[90, 90, 20, 20, 20, 60, 0, 0, 90, 90, 90, 90.0]])
    # March to May builds a shortage of 90. June takes it down to 40, then 50 and 60.
    assert water.driest_point(evaporation, rain).tolist() == [90]


@pytest.mark.parametrize(
    ("dryness", "need"), [(74, 150), (75, 165), (199, 235), (200, 255), (400, 255)]
)
def test_irrigation_need_changes_at_the_band_edges(dryness, need):
    assert water.load_irrigation_table().need("Maincrop potatoes", dryness) == need


def test_places_drier_than_the_published_table_are_flagged():
    table = water.load_irrigation_table()
    assert not table.is_off_the_scale(200)
    assert table.is_off_the_scale(201)
