"""The answers on the first page must match the published ratings."""

import re

import pandas as pd
import pytest

from cropping_options import your_land
from cropping_options.results import PERIODS, agreement
from cropping_options.rules import load_rules, load_soils
from cropping_options.settings import DATA_FOLDER, LOCATIONS, PROJECT_FOLDER, TABLES_FOLDER


@pytest.fixture(scope="module")
def data() -> dict:
    return your_land.chooser_data()


def test_every_location_can_be_chosen(data):
    offered = [place for places in data["counties"].values() for place in places]
    assert sorted(offered) == sorted(LOCATIONS) == sorted(data["answers"])


def test_answers_match_the_published_ratings(data):
    ratings = pd.read_csv(DATA_FOLDER / "ratings.csv", dtype=str)
    published = ratings.groupby(["location", "soil", "crop", "period"]).rating.apply(agreement)
    checked = 0
    for location in LOCATIONS:
        for soil in load_soils().values():
            for rule in load_rules():
                cells = data["answers"][location]["ratings"][soil.short_name][
                    your_land.slug(rule.crop)
                ]
                for period, cell in zip(PERIODS, cells, strict=True):
                    soil_name = soil.name if rule.uses_soil else "any"
                    expected = published[location, soil_name, rule.crop, period]
                    if cell["rating"] == "Too close to call":
                        shown = f"{cell['rating']}: {cell['vote']}"
                    elif cell["vote"]:
                        shown = f"{cell['rating']}, {cell['vote'].removesuffix(' futures')}"
                    else:
                        shown = cell["rating"]
                    assert shown == expected
                    checked += 1
    assert checked == 12 * 2 * 6 * 3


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
