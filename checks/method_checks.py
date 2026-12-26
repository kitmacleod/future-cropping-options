"""The checks quoted under "Checks we made" on the Methodology page.

Run with: python checks/method_checks.py
"""

import numpy as np
import pandas as pd

from cropping_options.settings import (
    APRIL_TO_SEPTEMBER,
    DAYS_IN_MONTH,
    FUTURES,
    LOCATIONS,
    RECORDED_YEARS,
)
from cropping_options.warmth import maize_heat_units_per_day, monthly_average_correction
from cropping_options.water import average_dryness, evaporation_scaling, hargreaves_evaporation
from cropping_options.weather import daily_sample, projected, recorded

DAYS_IN_MODEL_MONTH = 30
MARCH_TO_AUGUST = slice(2, 8)
JUNE_TO_AUGUST = slice(5, 8)


def heat_units_from_monthly_averages() -> None:
    """Compare April to October heat units from monthly averages with daily figures."""
    sample = daily_sample().set_index(["year", "month", "day"])
    places = list(LOCATIONS)
    tmax = sample.loc[sample.variable == "tmax_c", places]
    tmin = sample.loc[sample.variable == "tmin_c", places]
    by_month = ["year", "month"]

    daily = maize_heat_units_per_day(tmax, tmin).groupby(by_month).mean()
    monthly = maize_heat_units_per_day(tmax.groupby(by_month).mean(), tmin.groupby(by_month).mean())
    correction = monthly_average_correction()[monthly.index.get_level_values("month") - 1]
    corrected = monthly.add(correction, axis=0)

    def season(table: pd.DataFrame) -> pd.DataFrame:
        return table.groupby("year").sum() * DAYS_IN_MODEL_MONTH

    print("Heat units from monthly averages, as a share of daily figures")
    for name, table in [("before correction", monthly), ("after correction", corrected)]:
        share = season(table) / season(daily)
        print(f"  {name}: {share.min().min():.1%} to {share.max().max():.1%}")


def evaporation_against_published_station() -> None:
    """April to September evaporation in Norfolk, against RAF Marham (tests/test_water.py)."""
    latitude, _ = LOCATIONS["Norfolk"]
    scaling = evaporation_scaling("Norfolk")

    def season_total(weather) -> float:
        monthly = hargreaves_evaporation(weather, latitude) * scaling
        return monthly[:, APRIL_TO_SEPTEMBER].sum(axis=1).mean()

    print("Norfolk evaporation, April to September (published at Marham, 1981 to 2010: 535 mm)")
    for years in [(1981, 2010), RECORDED_YEARS]:
        totals = [season_total(projected("Norfolk", future, years)) for future in FUTURES]
        print(f"  modelled, {years[0]} to {years[1]}: {min(totals):.0f} to {max(totals):.0f} mm")
    print(f"  recorded, 2006 to 2025: {season_total(recorded('Norfolk')):.0f} mm")


def dryness_against_published_farm() -> None:
    """Model dryness for 1981 to 2000, to compare with a farm near Thetford (about 200 mm)."""
    values = [
        average_dryness("Norfolk", projected("Norfolk", future, (1981, 2000))) for future in FUTURES
    ]
    print(f"Norfolk dryness, 1981 to 2000: {min(values):.0f} to {max(values):.0f} mm")


def recorded_against_modelled_dryness() -> None:
    """Dryness for 2006 to 2025 from recorded weather and from each model run."""
    print("Dryness for 2006 to 2025 (mm)")
    for location in LOCATIONS:
        modelled = [
            average_dryness(location, projected(location, future, RECORDED_YEARS))
            for future in FUTURES
        ]
        from_records = average_dryness(location, recorded(location))
        print(
            f"  {location}: recorded {from_records:.0f}, "
            f"modelled {min(modelled):.0f} to {max(modelled):.0f}"
        )


def evaporation_scaling_over_time() -> None:
    """Does the evaporation scaling, fitted to 2006 to 2025, still hold by 2046?"""
    now = pd.Series({place: evaporation_scaling(place) for place in LOCATIONS})
    later = pd.Series({place: evaporation_scaling(place, (2037, 2056)) for place in LOCATIONS})
    print(f"Evaporation scaling: {now.min():.2f} to {now.max():.2f}")
    rise = 100 * (later - now)
    print(f"  rise by 2046: {rise.min():.1f} to {rise.max():.1f} percentage points")


def five_years_against_ten() -> None:
    """Is a separate "5 years ahead" view any different from "10 years ahead"?"""
    today, five, ten = (2007, 2026), (2022, 2041), (2027, 2046)

    def warmth_and_rain(location: str, future, years: tuple[int, int]) -> tuple[float, float]:
        weather = projected(location, future, years)
        days = DAYS_IN_MONTH[MARCH_TO_AUGUST]
        spring_summer = weather.average_temperature[:, MARCH_TO_AUGUST]
        warmth = (spring_summer * days).sum(axis=1).mean() / days.sum()
        return warmth, weather.rain[:, JUNE_TO_AUGUST].sum(axis=1).mean()

    changes = []
    for location in LOCATIONS:
        for future in FUTURES:
            base_warmth, base_rain = warmth_and_rain(location, future, today)
            for name, years in [("5 years", five), ("10 years", ten)]:
                warmth, rain = warmth_and_rain(location, future, years)
                changes.append(
                    {
                        "ahead": name,
                        "warming": warmth - base_warmth,
                        "rain": 100 * (rain / base_rain - 1),
                    }
                )
    average = pd.DataFrame(changes).groupby("ahead").mean()
    print("Average change from 2007-2026, March to August warmth and June to August rain")
    for name, row in average.iterrows():
        print(f"  {name} ahead: {row.warming:+.2f} °C, {row.rain:+.0f}% rain")
    spread = [
        projected(place, future, today)
        .average_temperature[:, MARCH_TO_AUGUST]
        .mean(axis=1)
        .std(ddof=1)
        for place in LOCATIONS
        for future in FUTURES
    ]
    print(f"  ordinary year-to-year variation: {np.mean(spread):.2f} °C")


if __name__ == "__main__":
    heat_units_from_monthly_averages()
    evaporation_against_published_station()
    dryness_against_published_farm()
    recorded_against_modelled_dryness()
    evaporation_scaling_over_time()
    five_years_against_ten()
