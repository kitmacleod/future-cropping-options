import numpy as np
import pytest

from cropping_options.rules import CutOff, WarmthRule, WaterRule, load_rules, load_soils
from cropping_options.weather import Weather

RULES = {rule.crop: rule for rule in load_rules()}
SOILS = load_soils()


def growing_seasons(averages: list[float]) -> Weather:
    """One year for each average temperature, the same in every month."""
    temperature = np.repeat(np.array(averages, float)[:, None], 12, axis=1)
    return Weather(temperature, temperature, np.full_like(temperature, 60))


@pytest.mark.parametrize(
    ("warm_years", "rating"), [(10, "Suits"), (8, "Suits"), (7, "Possible"), (0, "Possible")]
)
def test_eight_years_in_ten_must_be_warm_enough(warm_years, rating):
    weather = growing_seasons([14.0] * warm_years + [13.0] * (10 - warm_years))
    assert RULES["Wine grapes"].rate(weather, SOILS["medium"]) == rating


def test_too_many_cold_years_is_unsuitable():
    weather = growing_seasons([14.0] * 7 + [12.9] * 3)
    assert RULES["Wine grapes"].rate(weather, SOILS["medium"]) == "Unsuitable"


def test_reaching_the_cut_off_exactly_counts():
    assert CutOff(at_least=1400, share_of_years=0.5).is_met(np.array([1400, 1399]))


@pytest.mark.parametrize(
    ("crop", "soil", "expected_mm"),
    [
        ("Winter wheat", "medium", 155),
        ("Winter wheat", "light", 97),
        ("Potatoes", "medium", 117),
        ("Potatoes", "light", 73),
    ],
)
def test_water_supplied_by_each_soil(crop, soil, expected_mm):
    assert SOILS[soil].water_supplied(crop) == pytest.approx(expected_mm)


def summer(rain_a_month: float, temperature: float = 15.0) -> Weather:
    shape = (20, 12)
    warmth = np.full(shape, temperature)
    return Weather(warmth, warmth, np.full(shape, rain_a_month))


def test_wheat_rating_falls_as_summers_get_drier():
    wheat = RULES["Winter wheat"]
    ratings = [wheat.rate(summer(rain), SOILS["light"]) for rain in (100, 55, 30)]
    assert ratings == ["Suits", "Possible", "Unsuitable"]


def test_dry_potato_land_is_possible_because_it_can_be_irrigated():
    assert RULES["Potatoes"].rate(summer(5), SOILS["light"]) == "Possible"


def test_potatoes_are_unsuitable_where_spring_is_too_cold():
    assert RULES["Potatoes"].rate(summer(100, temperature=6), SOILS["medium"]) == "Unsuitable"


@pytest.mark.parametrize("rule", RULES.values(), ids=RULES.keys())
def test_every_rule_shows_its_evidence_and_status(rule):
    assert rule.about.in_words
    assert rule.about.evidence
    assert all(source["url"].startswith("https://") for source in rule.about.sources)
    assert rule.about.sources
    assert rule.about.status in ("Not yet reviewed", "First review done", "Specialist approved")


@pytest.mark.parametrize("rule", RULES.values(), ids=RULES.keys())
def test_the_words_readers_see_quote_the_real_cut_offs(rule):
    if isinstance(rule, WarmthRule):
        cut_offs = [rule.suits.at_least, rule.possible.at_least]
    else:
        cut_offs = [
            rule.suits_if_shortfall_up_to_mm,
            rule.possible_if_shortfall_up_to_mm,
            rule.minimum_spring_warmth,
        ]
    for cut_off in cut_offs:
        if cut_off is not None and np.isfinite(cut_off):
            assert f"{cut_off:,}" in rule.about.in_words


def water_rule(**changes) -> WaterRule:
    """A made-up rule whose crop always needs exactly 175 mm, whatever the weather."""
    settings = {
        "crop": "Winter wheat",
        "about": RULES["Winter wheat"].about,
        "need": {"constant": 175.0, "rain_factor": 0.0, "warmth_factor": 0.0},
        "suits_if_shortfall_up_to_mm": 20,
        "possible_if_shortfall_up_to_mm": 50,
    }
    return WaterRule(**(settings | changes))


@pytest.mark.parametrize(
    ("need", "rating"),
    [(175, "Suits"), (175.5, "Possible"), (205, "Possible"), (205.5, "Unsuitable")],
)
def test_a_shortfall_exactly_on_the_limit_still_passes(need, rating):
    # The clay loam gives wheat 155 mm, so these are 20, 20.5, 50 and 50.5 mm short.
    rule = water_rule(need={"constant": need, "rain_factor": 0.0, "warmth_factor": 0.0})
    assert rule.shortfall(summer(50), SOILS["medium"]) == need - 155
    assert rule.rate(summer(50), SOILS["medium"]) == rating


def test_a_very_wet_summer_leaves_no_need_for_soil_water():
    assert RULES["Winter wheat"].water_needed(summer(400, temperature=5)) == 0


def test_spring_exactly_warm_enough_passes():
    # January to June is 181.25 days, so 8 °C throughout is 1,450 day degrees.
    spring = summer(100, temperature=8)
    assert not water_rule(minimum_spring_warmth=1450).is_too_cold(spring)
    assert water_rule(minimum_spring_warmth=1450.5).is_too_cold(spring)
