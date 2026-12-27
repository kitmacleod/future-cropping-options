"""Work out a few results a second way, and compare them with the main code.

These sums use only the stored weather file and the published formulas. They do
not use the code under test to get the expected answer, so a mistake there
cannot hide here.
"""

import csv
import gzip
import math

import pytest

from cropping_options.results import weather_cases
from cropping_options.rules import (
    DrySummerCheck,
    Field,
    WarmthCheck,
    load_irrigation_choices,
    load_rules,
    load_soils,
)
from cropping_options.settings import LOCATIONS, WEATHER_FOLDER
from cropping_options.warmth import monthly_average_correction
from cropping_options.water import (
    average_dryness,
    evaporation_scaling,
    sunlight_above_atmosphere,
)
from cropping_options.weather import future_weather, recorded
from cropping_options.wet_ground import typical_wet_days

RULES = {rule.crop: rule for rule in load_rules()}
DAYS = {1: 31, 2: 28.25, 3: 31, 4: 30, 5: 31, 6: 30, 7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31}


@pytest.fixture(scope="module")
def norfolk() -> dict[tuple[str, int, int], float]:
    """Recorded Norfolk weather, by variable, year and month."""
    with gzip.open(WEATHER_FOLDER / "recorded-monthly.csv.gz", "rt") as file:
        return {
            (row["variable"], int(row["year"]), int(row["month"])): float(row["Norfolk"])
            for row in csv.DictReader(file)
        }


def average_temperature(weather, year, month) -> float:
    return (weather["tmax_c", year, month] + weather["tmin_c", year, month]) / 2


def test_wheat_water_shortfall_in_norfolk(norfolk):
    years, summer = range(2006, 2026), range(4, 10)
    rain = sum(norfolk["rain_mm", y, m] for y in years for m in summer) / 20
    warmth = sum(average_temperature(norfolk, y, m) * DAYS[m] for y in years for m in summer) / 20
    needed = 325.4 - 162.3 * math.log10(rain) + 0.08022 * warmth
    clay_loam_gives = 250 * 0.18 + 250 * 0.16 + 700 * 0.10

    field = Field(recorded("Norfolk"), 0, load_soils()["medium"], load_irrigation_choices()["none"])
    by_code = RULES["Winter wheat"].find(DrySummerCheck).shortfall(field)
    assert by_code == pytest.approx(needed - clay_loam_gives)


def test_sunflower_warmth_in_norfolk(norfolk):
    season = {4: 15, 5: 31, 6: 30, 7: 31, 8: 31, 9: 30}
    by_hand = [
        sum(max(average_temperature(norfolk, y, m) - 6, 0) * days for m, days in season.items())
        for y in range(2006, 2026)
    ]
    assert RULES["Sunflower"].find(WarmthCheck).warmth(recorded("Norfolk")) == pytest.approx(
        by_hand
    )


def test_future_july_rain_and_warmth_in_norfolk(norfolk):
    """One month of one future, from the projected file."""
    totals = {}
    with gzip.open(WEATHER_FOLDER / "projected-monthly.csv.gz", "rt") as file:
        for row in csv.DictReader(file):
            if (row["emissions"], row["run"], row["month"]) != ("high", "04", "7"):
                continue
            for period, (first, last) in {"base": (2006, 2025), "later": (2037, 2056)}.items():
                if first <= int(row["year"]) <= last:
                    key = row["variable"], period
                    totals[key] = totals.get(key, 0) + float(row["Norfolk"])
    warming = (totals["tmax_c", "later"] - totals["tmax_c", "base"]) / 20
    rain_ratio = totals["rain_mm", "later"] / totals["rain_mm", "base"]

    future = next(
        future
        for period, future, *_ in weather_cases("Norfolk")
        if period == "around 2046" and future.emissions == "high" and future.run == "04"
    )
    by_code = future_weather("Norfolk", future, "around 2046")
    july_2025 = (19, 6)
    assert by_code.tmax[july_2025] == pytest.approx(norfolk["tmax_c", 2025, 7] + warming)
    assert by_code.rain[july_2025] == pytest.approx(norfolk["rain_mm", 2025, 7] * rain_ratio)


def test_heat_unit_correction_for_april():
    """Daily heat units less those from the month's averages, averaged over all places."""

    def heat_units(high, low):
        day = max(3.33 * max(high - 10, 0) - 0.084 * max(high - 10, 0) ** 2, 0)
        return (day + 1.8 * max(low - 4.4, 0)) / 2

    temperatures = {}
    with gzip.open(WEATHER_FOLDER / "projected-daily-sample.csv.gz", "rt") as file:
        for row in csv.DictReader(file):
            if row["month"] == "4":
                for place in LOCATIONS:
                    key = place, row["year"], row["variable"]
                    temperatures.setdefault(key, []).append(float(row[place]))
    gaps = []
    for place in LOCATIONS:
        for year in ("2010", "2011", "2012"):
            highs = temperatures[place, year, "tmax_c"]
            lows = temperatures[place, year, "tmin_c"]
            from_days = sum(map(heat_units, highs, lows)) / len(highs)
            from_averages = heat_units(sum(highs) / len(highs), sum(lows) / len(lows))
            gaps.append(from_days - from_averages)
    assert monthly_average_correction()[3] == pytest.approx(sum(gaps) / len(gaps))


def test_average_dryness_in_norfolk(norfolk):
    """Hargreaves evaporation less rain, month by month, for all 20 years."""
    latitude = math.radians(52.70)
    middle_of_month = [15, 46, 75, 105, 136, 166, 197, 228, 258, 289, 319, 350]
    sunlight = {}  # MJ/m² a day at the top of the atmosphere, FAO equation 21
    for month, day in enumerate(middle_of_month, start=1):
        distance = 1 + 0.033 * math.cos(2 * math.pi * day / 365)
        tilt = 0.409 * math.sin(2 * math.pi * day / 365 - 1.39)
        sunset = math.acos(-math.tan(latitude) * math.tan(tilt))
        sunlight[month] = (
            37.6
            * distance
            * (
                sunset * math.sin(latitude) * math.sin(tilt)
                + math.cos(latitude) * math.cos(tilt) * math.sin(sunset)
            )
        )
    driest = []
    for year in range(2006, 2026):
        shortage, worst = 0.0, 0.0
        for month in range(1, 13):
            high, low = norfolk["tmax_c", year, month], norfolk["tmin_c", year, month]
            per_day = 0.0023 * 0.408 * sunlight[month]
            per_day *= ((high + low) / 2 + 17.8) * math.sqrt(high - low)
            evaporation = per_day * DAYS[month] * evaporation_scaling("Norfolk")
            shortage = max(shortage + evaporation - norfolk["rain_mm", year, month], 0)
            worst = max(worst, shortage)
        driest.append(worst)
    # The FAO guide rounds 24 x 60 / pi x 0.082 to 37.6, so allow a small difference.
    assert average_dryness("Norfolk", recorded("Norfolk")) == pytest.approx(
        sum(driest) / 20, rel=0.002
    )


def test_maize_heat_units_in_norfolk(norfolk):
    """Mid-April to mid-October, with the monthly correction added to every day."""
    season = {4: 15, 5: 31, 6: 30, 7: 31, 8: 31, 9: 30, 10: 15}
    correction = monthly_average_correction()
    by_hand = []
    for year in range(2006, 2026):
        total = 0.0
        for month, days in season.items():
            high, low = norfolk["tmax_c", year, month], norfolk["tmin_c", year, month]
            day = max(3.33 * max(high - 10, 0) - 0.084 * max(high - 10, 0) ** 2, 0)
            night = 1.8 * max(low - 4.4, 0)
            total += ((day + night) / 2 + correction[month - 1]) * days
        by_hand.append(total)
    assert RULES["Forage maize"].find(WarmthCheck).warmth(recorded("Norfolk")) == pytest.approx(
        by_hand
    )


def test_wet_days_in_norfolk(norfolk):
    """Day by day: grass dries the soil, rain refills it, and full days are counted."""
    latitude, holds = 52.70, 125
    sunlight = sunlight_above_atmosphere(latitude)
    used, wet = 0.0, {}
    for year in range(2006, 2026):
        for month in range(1, 13):
            high, low = norfolk["tmax_c", year, month], norfolk["tmin_c", year, month]
            thirst = 0.0023 * 0.408 * sunlight[month - 1]
            thirst *= ((high + low) / 2 + 17.8) * math.sqrt(high - low)
            thirst *= evaporation_scaling("Norfolk")
            rain = norfolk["rain_mm", year, month] / DAYS[month]
            winter = year if month >= 7 else year - 1  # years run from July to June
            for _ in range(int(DAYS[month])):
                left = holds - used
                drying = thirst if left >= holds / 2 else thirst * left / (holds / 2)
                used = max(used + drying - rain, 0)
                wet[winter] = wet.get(winter, 0) + (used == 0)
    full_winters = sorted(wet[winter] for winter in range(2006, 2025))
    assert typical_wet_days("Norfolk", recorded("Norfolk")) == full_winters[9]
