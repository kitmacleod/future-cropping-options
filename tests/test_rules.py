import re

import numpy as np
import pytest

from cropping_options.rules import (
    ColdSpringCheck,
    CutOff,
    DrySummerCheck,
    Field,
    Irrigation,
    SoilTypeCheck,
    WarmthCheck,
    load_irrigation_choices,
    load_rules,
    load_soils,
)
from cropping_options.weather import Weather

RULES = {rule.crop: rule for rule in load_rules()}
SOILS = load_soils()
IRRIGATION = load_irrigation_choices()


def field(weather, soil="medium", irrigation="none", wet_days=0) -> Field:
    """Land with no wet ground problem, unless the test gives it wet days."""
    return Field(weather, wet_days, SOILS[soil], IRRIGATION[irrigation])


def growing_seasons(averages: list[float]) -> Weather:
    """One year for each average temperature, the same in every month."""
    temperature = np.repeat(np.array(averages, float)[:, None], 12, axis=1)
    return Weather(temperature, temperature, np.full_like(temperature, 60))


@pytest.mark.parametrize(
    ("warm_years", "rating"), [(10, "Suits"), (8, "Suits"), (7, "Possible"), (0, "Possible")]
)
def test_eight_years_in_ten_must_be_warm_enough(warm_years, rating):
    weather = growing_seasons([14.0] * warm_years + [13.0] * (10 - warm_years))
    assert RULES["Wine grapes"].rate(field(weather)) == rating


def test_too_many_cold_years_is_unsuitable():
    weather = growing_seasons([14.0] * 7 + [12.9] * 3)
    assert RULES["Wine grapes"].rate(field(weather)) == "Unsuitable"


def test_reaching_the_cut_off_exactly_counts():
    assert CutOff(at_least=1400, share_of_years=0.5).is_met(np.array([1400, 1399]))


@pytest.mark.parametrize(
    ("rooting_like", "soil", "expected_mm"),
    [
        ("wheat", "light", 97),
        ("wheat", "medium", 155),
        ("wheat", "heavy", 138.5),
        ("potatoes", "light", 73),
        ("potatoes", "medium", 117),
        ("potatoes", "heavy", 114.5),
    ],
)
def test_water_supplied_by_each_soil(rooting_like, soil, expected_mm):
    assert SOILS[soil].water_supplied(rooting_like) == pytest.approx(expected_mm)


def summer(rain_a_month: float, temperature: float = 15.0) -> Weather:
    shape = (20, 12)
    warmth = np.full(shape, temperature)
    return Weather(warmth, warmth, np.full(shape, rain_a_month))


def test_wheat_rating_falls_as_summers_get_drier():
    wheat = RULES["Winter wheat"]
    ratings = [wheat.rate(field(summer(rain), "light")) for rain in (100, 55, 30)]
    assert ratings == ["Suits", "Possible", "Unsuitable"]


def test_irrigation_rescues_potatoes_on_dry_land():
    ratings = {
        choice: RULES["Potatoes"].rate(field(summer(40), "light", choice)) for choice in IRRIGATION
    }
    assert ratings == {"none": "Unsuitable", "some": "Possible", "plenty": "Suits"}


@pytest.mark.parametrize("crop", ["Forage maize", "Soya"])
def test_dry_soil_alone_never_makes_maize_or_soya_unsuitable(crop):
    check = RULES[crop].find(DrySummerCheck)
    assert check.rate(field(summer(5), "light")) == "Possible"
    assert check.rate(field(summer(5), "light", "plenty")) == "Suits"


def test_potatoes_are_unsuitable_where_spring_is_too_cold():
    assert RULES["Potatoes"].rate(field(summer(100, temperature=6))) == "Unsuitable"


@pytest.mark.parametrize("rule", RULES.values(), ids=RULES.keys())
def test_every_rule_shows_its_evidence_and_status(rule):
    assert rule.about.in_words
    assert rule.about.evidence
    assert all(source["url"].startswith("https://") for source in rule.about.sources)
    assert rule.about.sources
    assert rule.about.status in ("Not yet reviewed", "First review done", "Specialist approved")


@pytest.mark.parametrize("rule", RULES.values(), ids=RULES.keys())
def test_the_words_readers_see_quote_the_real_cut_offs(rule):
    cut_offs = []
    if warmth := rule.find(WarmthCheck):
        cut_offs += [warmth.suits.at_least, warmth.possible.at_least]
    if dry := rule.find(DrySummerCheck):
        cut_offs += [dry.suits_if_shortfall_up_to_mm, dry.possible_if_shortfall_up_to_mm]
    if cold := rule.find(ColdSpringCheck):
        cut_offs.append(cold.minimum_day_degrees)
    for cut_off in cut_offs:
        if np.isfinite(cut_off):
            assert re.search(rf"(?<![\d,]){cut_off:,}(?![\d,])", rule.about.in_words)


@pytest.mark.parametrize("rule", RULES.values(), ids=RULES.keys())
def test_the_words_readers_see_name_the_less_suited_soils(rule):
    check = rule.find(SoilTypeCheck)
    less_suited = check.less_suited_soils if check else ()
    for soil in ("light", "heavy"):
        named = re.search(rf"on {SOILS[soil].name.lower()}\b", rule.about.in_words)
        assert bool(named) == (soil in less_suited)


def dry_summer_check(need_mm: float) -> DrySummerCheck:
    """A made-up check that always needs the same water, whatever the weather."""
    need = {"constant": need_mm, "rain_factor": 0.0, "warmth_factor": 0.0}
    return DrySummerCheck("wheat", need, 20, 50)


@pytest.mark.parametrize(
    ("need", "rating"),
    [(175, "Suits"), (175.5, "Possible"), (205, "Possible"), (205.5, "Unsuitable")],
)
def test_a_shortfall_exactly_on_the_limit_still_passes(need, rating):
    # The clay loam gives wheat 155 mm, so these are 20, 20.5, 50 and 50.5 mm short.
    check = dry_summer_check(need)
    assert check.shortfall(field(summer(50))) == need - 155
    assert check.rate(field(summer(50))) == rating


@pytest.mark.parametrize(
    ("covers_mm", "left_short"), [(0, 45), (30, 15), (45, 0), (200, 0), (float("inf"), 0)]
)
def test_irrigation_makes_up_a_shortage_and_no_more(covers_mm, left_short):
    irrigated = Field(summer(50), 0, SOILS["medium"], Irrigation("Test", "test", covers_mm))
    assert dry_summer_check(200).shortfall(irrigated) == left_short


def test_irrigation_adds_nothing_where_the_soil_has_water_to_spare():
    check = dry_summer_check(100)
    assert check.shortfall(field(summer(50), irrigation="plenty")) == -55


def test_a_very_wet_summer_leaves_no_need_for_soil_water():
    check = RULES["Winter wheat"].find(DrySummerCheck)
    assert check.water_needed(summer(400, temperature=5)) == 0


def test_spring_exactly_warm_enough_passes():
    # January to June is 181.25 days, so 8 °C throughout is 1,450 day degrees.
    spring = field(summer(100, temperature=8))
    assert ColdSpringCheck(1450).rate(spring) == "Suits"
    assert ColdSpringCheck(1450.5).rate(spring) == "Unsuitable"


def test_a_crop_is_only_as_good_as_its_worst_check():
    wheat = RULES["Winter wheat"]
    wet_clay = field(summer(100), "heavy", wet_days=210)
    assert wheat.find(DrySummerCheck).rate(wet_clay) == "Suits"
    assert wheat.rate(wet_clay) == "Unsuitable"
    assert wheat.held_back_by(wet_clay) == ["wet ground"]


def test_only_the_worst_problems_are_named():
    potatoes = RULES["Potatoes"]
    assert potatoes.held_back_by(field(summer(100), "heavy", wet_days=210)) == ["wet ground"]
    both = ["a less suitable soil", "wet ground"]
    assert potatoes.held_back_by(field(summer(100), "heavy", wet_days=140)) == both
    assert potatoes.held_back_by(field(summer(100), "medium", wet_days=140)) == []


def test_irrigation_cannot_mend_wet_ground():
    wheat = RULES["Winter wheat"]
    for choice in IRRIGATION:
        assert wheat.rate(field(summer(100), "heavy", choice, wet_days=210)) == "Unsuitable"
