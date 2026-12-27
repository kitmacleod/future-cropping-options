"""The answers on the first page must match the published ratings."""

import re
from itertools import product

import pandas as pd
import pytest

from cropping_options import your_land
from cropping_options.results import PERIODS, agreement, weather_cases
from cropping_options.rules import Field, load_irrigation_choices, load_rules, load_soils
from cropping_options.settings import DATA_FOLDER, LOCATIONS, PROJECT_FOLDER, TABLES_FOLDER


@pytest.fixture(scope="module")
def data() -> dict:
    return your_land.chooser_data()


def test_every_location_can_be_chosen(data):
    offered = [place for places in data["counties"].values() for place in places]
    assert sorted(offered) == sorted(LOCATIONS) == sorted(data["answers"])


def test_answers_match_the_published_ratings(data):
    ratings = pd.read_csv(DATA_FOLDER / "ratings.csv", dtype=str)
    published = ratings.groupby(["location", "soil", "irrigation", "crop", "period"]).rating.apply(
        agreement
    )
    checked = 0
    for location, soil, irrigation, rule in product(
        LOCATIONS, load_soils().values(), load_irrigation_choices().values(), load_rules()
    ):
        by_crop = data["answers"][location]["ratings"][soil.short_name][irrigation.short_name]
        for period, cell in zip(PERIODS, by_crop[your_land.slug(rule.crop)], strict=True):
            if cell["rating"] == "Too close to call":
                shown = f"{cell['rating']}: {cell['vote']}"
            elif cell["vote"]:
                shown = f"{cell['rating']}, {cell['vote'].removesuffix(' futures')}"
            else:
                shown = cell["rating"]
            assert shown == published[location, soil.name, irrigation.short_name, rule.crop, period]
            assert bool(cell["heldBackBy"]) == (cell["rating"] != "Suits") or cell["vote"]
            checked += 1
    assert checked == 12 * 3 * 3 * 6 * 3


def test_soil_changes_the_answer_in_every_scottish_county(data):
    for county in data["counties"]["Scotland"]:
        ratings = data["answers"][county]["ratings"]
        for crop in ("winter-wheat", "potatoes"):
            now = {soil: ratings[soil]["none"][crop][0]["rating"] for soil in ratings}
            assert now["heavy"] != now["medium"]


def test_every_choice_on_the_form_has_answers(data):
    form = (PROJECT_FOLDER / "_content" / "index.md").read_text()
    offered = re.findall(r'<option value="(\w+)">', form)
    assert offered == [*load_soils(), *load_irrigation_choices()]
    script = (PROJECT_FOLDER / "your-land.js").read_text()
    for name in offered:
        assert re.search(rf'\b{name}: "', script)


def field_at(location: str, soil: str, irrigation: str) -> Field:
    now = weather_cases(location)[0]
    return Field(
        now.weather, now.wet_days, load_soils()[soil], load_irrigation_choices()[irrigation]
    )


def test_figures_say_what_irrigation_leaves():
    wheat, potatoes = load_rules()[:2]
    before = "soil water is 73 mm short"
    assert your_land.key_figure(potatoes, [field_at("Kent", "light", "none")]) == before
    some = your_land.key_figure(potatoes, [field_at("Kent", "light", "some")])
    assert some == f"{before}, or 23 mm after irrigation"
    plenty = your_land.key_figure(potatoes, [field_at("Kent", "light", "plenty")])
    assert plenty == f"{before}, and irrigation makes that up"
    assert "irrigation" not in your_land.key_figure(wheat, [field_at("Ayrshire", "light", "some")])


def test_dryness_matches_the_published_figures(data):
    published = pd.read_csv(DATA_FOLDER / "irrigation-need.csv").set_index("location")
    for location, row in published.iterrows():
        now, _, later = data["answers"][location]["dryness"]
        assert now == [row.dryness_now_mm] * 2
        assert later == [row.dryness_2046_low_mm, row.dryness_2046_high_mm]


@pytest.mark.parametrize(
    ("shortfalls", "words"),
    [
        ([31], "31 mm short"),
        ([-27], "27 mm to spare"),
        ([12, 39], "12 to 39 mm short"),
        ([-26, -7], "7 to 26 mm to spare"),
        ([-22, 6], "between 6 mm short and 22 mm to spare"),
    ],
)
def test_water_shortfalls_in_words(shortfalls, words):
    assert your_land._water_figure(shortfalls) == f"soil water is {words}"


def test_score_rises_as_ratings_improve():
    mixed = ["Suits"] * 4 + ["Possible"] * 4
    assert your_land.score(["Possible"]) < your_land.score(mixed) < your_land.score(["Suits"])


def test_every_crop_has_a_caution_and_an_evidence_section():
    script = (PROJECT_FOLDER / "your-land.js").read_text()
    evidence = (PROJECT_FOLDER / "_content" / "evidence.md").read_text()
    for rule in load_rules():
        name = your_land.slug(rule.crop)
        assert re.search(rf'"{name}": ".+"', script)
        assert f"{{#{name}}}" in evidence


def test_published_answers_are_up_to_date(tmp_path):
    your_land.write_chooser_data(tmp_path)
    published = (TABLES_FOLDER / your_land.FILE_NAME).read_text()
    assert (tmp_path / your_land.FILE_NAME).read_text() == published
