"""The tables readers see must say what the results say."""

import pandas as pd
import pytest

from cropping_options import pages
from cropping_options.results import dryness_and_irrigation, rate_everything
from cropping_options.rules import load_rules
from cropping_options.water import average_dryness
from cropping_options.weather import Weather, recorded


def cells(table: str) -> list[list[str]]:
    """The body of a Markdown table, as rows of cells."""
    return [[cell.strip() for cell in line.split("|")[1:-1]] for line in table.splitlines()[2:]]


def first_number(cell: str) -> float:
    return float(cell.split()[0].replace(",", ""))


def test_markdown_table():
    table = pages.markdown_table(["Crop", "mm"], [["Wheat", 155]])
    assert table == "| Crop | mm |\n| --- | --- |\n| Wheat | 155 |\n"


@pytest.mark.parametrize(
    ("rating", "style"),
    [
        ("Suits, 7 of 8", "r-suits"),
        ("Possible", "r-possible"),
        ("Unsuitable", "r-unsuitable"),
        ("Too close to call: 4 suits, 4 possible", "r-close"),
    ],
)
def test_each_rating_gets_its_own_colour(rating, style):
    assert pages.coloured(rating) == f"[{rating}]{{.{style}}}"


def test_ratings_table_shows_clay_loam_without_irrigation():
    ratings = rate_everything()
    kent = cells(pages.ratings_table(ratings, "now"))[0]
    expected = ratings[
        (ratings.location == "Kent")
        & (ratings.period == "now")
        & (ratings.soil == "Clay loam")
        & (ratings.irrigation == "none")
    ].set_index("crop")
    assert kent[0] == "Kent"
    assert kent[1:] == [pages.coloured(expected.rating[rule.crop]) for rule in load_rules()]


def test_a_plus_marks_places_drier_than_the_published_table():
    row = dryness_and_irrigation().iloc[0].copy()
    row["beyond_published_table_now"] = False
    row["beyond_published_table_2046_low"] = False
    row["beyond_published_table_2046_high"] = True
    row["sugar_beet_now_mm"], row["sugar_beet_2046_low_mm"] = 130, 145
    row["sugar_beet_2046_high_mm"] = 175
    table = cells(pages.irrigation_table(pd.DataFrame([row])))
    assert table[0][-2:] == ["130", "145 to 175+"]


def test_soya_example_ratings_follow_from_the_years_shown():
    for _, _, suits, possible, rating in cells(pages.warmth_example()):
        expected = (
            "Suits"
            if first_number(suits) >= 16
            else "Possible"
            if first_number(possible) >= 16
            else "Unsuitable"
        )
        assert rating == pages.coloured(expected)
        assert suits.endswith("of 20")


def test_wheat_example_adds_up():
    rain, warmth, needs, gives, difference, _ = cells(pages.water_example())
    for soil in (1, 2, 3):
        amount = first_number(difference[soil])
        spare = amount if "to spare" in difference[soil] else -amount
        assert first_number(gives[soil]) - first_number(needs[soil]) == pytest.approx(spare, abs=1)
    assert 200 < first_number(rain[1]) < 500
    assert 2000 < first_number(warmth[1]) < 3500


@pytest.mark.parametrize(
    ("by", "keep", "value"), [("soil", "irrigation", "none"), ("irrigation", "soil", "Loamy sand")]
)
def test_comparison_tables_match_the_ratings(by, keep, value):
    ratings = rate_everything()
    table = pages.comparison_table(ratings, by, keep, value)
    headings = [cell.strip() for cell in table.splitlines()[0].split("|")[2:-1]]
    shown = ratings[(ratings.period == "now") & (ratings[keep] == value)]
    for location, *row in cells(table):
        for heading, cell in zip(headings, row, strict=True):
            crop, option = heading.split(": ")
            match = shown[
                (shown.location == location)
                & (shown.crop == crop)
                & (shown[by].str.lower() == option)
            ]
            assert cell == pages.coloured(match.rating.item())


def test_dryness_example_adds_up():
    """Each month: last month's shortage, plus evaporation, less rain, never below zero."""
    shortage = 0.0
    rows = cells(pages.dryness_example())
    assert [row[0] for row in rows][::11] == ["January", "December"]
    for _, evaporation, rain, shown in rows:
        shortage = max(shortage + float(evaporation) - float(rain), 0)
        assert float(shown) == pytest.approx(shortage, abs=1.5)
        shortage = float(shown)


def test_dryness_example_shows_the_latest_recorded_year():
    latest_year = recorded("Norfolk")
    latest_year = Weather(latest_year.tmax[-1:], latest_year.tmin[-1:], latest_year.rain[-1:])
    driest = max(float(row[-1]) for row in cells(pages.dryness_example()))
    assert driest == pytest.approx(average_dryness("Norfolk", latest_year), abs=0.5)
