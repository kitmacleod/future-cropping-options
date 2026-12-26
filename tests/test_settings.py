import pytest

from cropping_options.settings import (
    DAYS_IN_MONTH,
    FUTURE_PERIODS,
    FUTURES,
    LOCATIONS,
    RECORDED_YEARS,
)

# The Ordnance Survey 100 km square each location should be in, as the number of
# whole 100 km east and north of the National Grid's origin. TG, for example, is
# (6, 3). A mistyped or swapped coordinate usually lands in another square.
EXPECTED_SQUARES = {
    "Kent": (5, 1),  # TQ
    "Norfolk": (6, 3),  # TG
    "Cambridgeshire": (5, 2),  # TL
    "Herefordshire": (3, 2),  # SO
    "Devon": (3, 0),  # SY
    "Vale of Glamorgan": (2, 1),  # SS
    "Pembrokeshire": (1, 2),  # SM
    "Cheshire": (3, 3),  # SJ
    "Vale of York": (4, 4),  # SE
    "Ayrshire": (2, 6),  # NS
    "East Lothian": (3, 6),  # NT
    "Aberdeenshire": (3, 8),  # NJ
}


@pytest.mark.parametrize("location", LOCATIONS)
def test_each_location_is_where_its_name_says(location):
    pyproj = pytest.importorskip("pyproj")
    to_national_grid = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)
    latitude, longitude = LOCATIONS[location]
    easting, northing = to_national_grid.transform(longitude, latitude)
    assert (easting // 100_000, northing // 100_000) == EXPECTED_SQUARES[location]


@pytest.mark.parametrize("years", [RECORDED_YEARS, *FUTURE_PERIODS.values()])
def test_every_period_is_twenty_years(years):
    first, last = years
    assert last - first + 1 == 20


def test_there_are_eight_different_futures():
    assert len(set(FUTURES)) == 8


def test_months_have_the_right_number_of_days():
    # February's extra quarter of a day allows for leap years.
    assert DAYS_IN_MONTH.tolist() == [31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
