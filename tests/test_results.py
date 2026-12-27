"""How ratings and dryness from the separate futures are brought together."""

import pandas as pd
import pytest

from cropping_options import results
from cropping_options.results import Case
from cropping_options.settings import FUTURES


def test_agreement_needs_six_of_eight_futures():
    assert results.agreement(pd.Series(["Suits"] * 6 + ["Possible"] * 2)) == "Suits, 6 of 8"
    split = results.agreement(pd.Series(["Possible"] * 3 + ["Suits"] * 5))
    assert split == "Too close to call: 5 suits, 3 possible"


def test_recorded_weather_has_one_rating_so_no_count_is_shown():
    assert results.agreement(pd.Series(["Unsuitable"])) == "Unsuitable"


def test_each_place_is_rated_once_now_and_eight_times_for_each_later_period():
    cases = [(period, future) for period, future, *_ in results.weather_cases("Kent")]
    assert cases[0] == ("now", None)
    assert cases[1:9] == [("next 10 years", future) for future in FUTURES]
    assert cases[9:] == [("around 2046", future) for future in FUTURES]


def test_ratings_table_has_every_combination_once():
    ratings = results.rate_everything()
    # 12 places, 17 sets of weather, 6 crops, 3 soils and 3 irrigation choices.
    assert len(ratings) == 12 * 17 * 6 * 3 * 3
    assert not ratings.drop(columns="rating").duplicated().any()
    now = ratings[ratings.period == "now"]
    assert set(now.emissions) == set(now.run) == {"recorded"}
    later = ratings[ratings.period != "now"]
    assert set(later.emissions) == {"low", "high"}
    assert set(later.run) == {"01", "04", "06", "15"}
    assert set(ratings.soil) == {"Loamy sand", "Clay loam", "Clay"}
    assert set(ratings.irrigation) == {"none", "some", "plenty"}


def test_more_irrigation_never_makes_a_rating_worse():
    points = {"Suits": 2, "Possible": 1, "Unsuitable": 0}
    ratings = results.rate_everything()
    keys = [column for column in ratings if column not in ("irrigation", "rating")]
    score = ratings.assign(rating=ratings.rating.map(points))
    by_choice = score.pivot(index=keys, columns="irrigation", values="rating")
    assert (by_choice["none"] <= by_choice["some"]).all()
    assert (by_choice["some"] <= by_choice["plenty"]).all()


@pytest.fixture
def made_up_dryness(monkeypatch):
    """One place with a known dryness for each period and future."""
    next_10_years = [90, 60, 80, 70, 95, 85, 99, 88]
    around_2046 = [130, 210, 140, 120, 150, 160, 170, 180]
    cases = [Case("now", None, 50, 0)]
    cases += [
        Case("next 10 years", future, d, 0)
        for future, d in zip(FUTURES, next_10_years, strict=True)
    ]
    cases += [
        Case("around 2046", future, d, 0) for future, d in zip(FUTURES, around_2046, strict=True)
    ]
    monkeypatch.setattr(results, "LOCATIONS", {"Somewhere": (52, 0)})
    monkeypatch.setattr(results, "weather_cases", lambda location: cases)
    monkeypatch.setattr(results, "average_dryness", lambda location, dryness: dryness)


def test_dryness_shows_the_lowest_and_highest_future(made_up_dryness):
    row = results.dryness_and_irrigation().iloc[0]
    assert row.dryness_now_mm == 50
    assert (row.dryness_next10_low_mm, row.dryness_next10_high_mm) == (60, 99)
    assert (row.dryness_2046_low_mm, row.dryness_2046_high_mm) == (120, 210)


def test_irrigation_need_follows_the_dryness(made_up_dryness):
    row = results.dryness_and_irrigation().iloc[0]
    # Table 1.8 bands for 50, 120 and 210 mm.
    assert row.sugar_beet_now_mm == 85
    assert (row.sugar_beet_2046_low_mm, row.sugar_beet_2046_high_mm) == (115, 175)
    off_the_table = [
        row.beyond_published_table_now,
        row.beyond_published_table_2046_low,
        row.beyond_published_table_2046_high,
    ]
    assert off_the_table == [False, False, True]
