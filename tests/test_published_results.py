"""The files in the repository must match what the code and rules produce.

If one of these fails after you change a rule on purpose, run
`python -m cropping_options` to refresh the published files.
"""

import pandas as pd
import pytest

from cropping_options.pages import write_tables
from cropping_options.results import agreement, dryness_and_irrigation, rate_everything
from cropping_options.settings import DATA_FOLDER, TABLES_FOLDER


@pytest.fixture(scope="module")
def ratings() -> pd.DataFrame:
    return rate_everything()


@pytest.fixture(scope="module")
def water() -> pd.DataFrame:
    return dryness_and_irrigation()


def test_published_ratings_are_up_to_date(ratings):
    published = pd.read_csv(DATA_FOLDER / "ratings.csv", dtype=str)
    pd.testing.assert_frame_equal(ratings.astype(str), published.astype(str), check_dtype=False)


def test_published_irrigation_figures_are_up_to_date(water):
    published = pd.read_csv(DATA_FOLDER / "irrigation-need.csv")
    pd.testing.assert_frame_equal(water, published, check_dtype=False)


def test_page_tables_are_up_to_date(ratings, water, tmp_path):
    write_tables(ratings, water, tmp_path)
    rebuilt = {path.name: path.read_text() for path in tmp_path.iterdir()}
    published = {path.name: path.read_text() for path in TABLES_FOLDER.glob("*.md")}
    assert rebuilt == published


def test_agreement_needs_six_of_eight_futures():
    assert agreement(pd.Series(["Suits"] * 6 + ["Possible"] * 2)) == "Suits, 6 of 8"
    split = agreement(pd.Series(["Possible"] * 3 + ["Suits"] * 5))
    assert split == "Too close to call: 5 suits, 3 possible"
