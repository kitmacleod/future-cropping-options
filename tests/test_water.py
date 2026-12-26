"""Tests for summer dryness and irrigation need.

Why Lyon, Brussels and Bangkok? To know a formula is coded correctly, we need a
case where someone else has published both the weather and the right answer. The
FAO guide that sets out these formulas (Irrigation and Drainage Paper 56,
https://www.fao.org/4/x0490e/x0490e08.htm) works through those three places.
The physics is the same everywhere, so the places do not matter for that.

A separate test then checks the result for the UK against published figures for
a weather station in Norfolk.
"""

import numpy as np
import pytest

from cropping_options import water
from cropping_options.settings import (
    APRIL_TO_SEPTEMBER,
    CALIBRATION_FUTURE,
    DAYS_IN_MONTH,
    LOCATIONS,
)
from cropping_options.weather import Weather, projected

APRIL, JULY = 3, 6


def same_all_year(value: float) -> np.ndarray:
    return np.full((1, 12), value)


def test_hargreaves_matches_fao_example_20():
    """Lyon in July: 5.0 mm a day."""
    weather = Weather(same_all_year(26.6), same_all_year(14.8), same_all_year(0))
    per_day = water.hargreaves_evaporation(weather, latitude=45.72) / DAYS_IN_MONTH
    assert per_day[0, JULY] == pytest.approx(5.0, abs=0.05)


@pytest.mark.parametrize(
    ("example", "month", "inputs", "published"),
    [
        # A hot, still climate. We leave out heat stored in the soil.
        (
            "17: Bangkok in April",
            APRIL,
            {
                "tmax": 34.8,
                "tmin": 25.6,
                "sunshine": 22.65,
                "vapour": 2.85 / 4.42,
                "wind": 2 / 0.748,
                "latitude": 13.73,
            },
            5.72,
        ),
        # Close to conditions in south-east England.
        (
            "18: Brussels in July",
            JULY,
            {
                "tmax": 21.5,
                "tmin": 12.3,
                "sunshine": 22.07,
                "vapour": 1.409 / 1.997,
                "wind": 2.78,
                "latitude": 50.80,
            },
            3.88,
        ),
    ],
)
def test_penman_monteith_matches_fao_examples(example, month, inputs, published):
    """Published answers are in mm a day."""
    megajoules_to_watts = 1 / 0.0864
    per_day = (
        water.penman_monteith_evaporation(
            Weather(same_all_year(inputs["tmax"]), same_all_year(inputs["tmin"]), same_all_year(0)),
            sunshine=same_all_year(inputs["sunshine"] * megajoules_to_watts),
            humidity=same_all_year(100 * inputs["vapour"]),
            wind_at_10m=same_all_year(inputs["wind"]),
            latitude=inputs["latitude"],
        )
        / DAYS_IN_MONTH
    )
    assert per_day[0, month] == pytest.approx(published, rel=0.02)


def test_growing_season_evaporation_in_norfolk_is_close_to_published_figures():
    """Compare with RAF Marham, Norfolk, for 1981 to 2010.

    Monthly averages in mm from Table 2 of a Cranfield University study, worked out
    from the station's own temperature, sunshine, wind and humidity:
    https://dspace.lib.cranfield.ac.uk/bitstream/1826/10661/1/Scale_impacts_on_spatial_variability_in_reference_evapotranspiration-2015.pdf

    Marham is about 35 km from our Norfolk point, so this is a check that we are
    in the right range, not an exact test. Our total is about 7% lower. Single
    months differ by more, up to 15% in April.
    """
    marham_april_to_september = 64.7 + 91.8 + 99.6 + 114.2 + 100.3 + 63.9
    weather = projected("Norfolk", CALIBRATION_FUTURE, (1981, 2010))
    latitude, _ = LOCATIONS["Norfolk"]
    monthly = water.hargreaves_evaporation(weather, latitude) * water.evaporation_scaling("Norfolk")
    ours = monthly.mean(axis=0)[APRIL_TO_SEPTEMBER].sum()
    assert ours == pytest.approx(marham_april_to_september, rel=0.10)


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
