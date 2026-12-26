"""How warm a growing season is, in the three measures the crop rules use."""

from datetime import date, timedelta
from functools import cache

import numpy as np

from cropping_options.settings import DAYS_IN_MONTH
from cropping_options.weather import Weather, daily_sample

SUNFLOWER_BASE_TEMPERATURE = 6  # °C, below which sunflower barely grows


def days_in_season(first_day: str, last_day: str) -> np.ndarray:
    """How many days of each month fall in a season, both ends included.

    Dates are "MM-DD". For example, "04-16" to "10-15" counts 15 days of April,
    every day of May to September, and 15 days of October.
    """
    any_ordinary_year = 2025
    day = date.fromisoformat(f"{any_ordinary_year}-{first_day}")
    last = date.fromisoformat(f"{any_ordinary_year}-{last_day}")
    days = np.zeros(12)
    while day <= last:
        days[day.month - 1] += 1
        day += timedelta(days=1)
    return days


def day_degrees(weather: Weather, base: float, days: np.ndarray) -> np.ndarray:
    """Warmth above a base temperature, added up over the given days, for each year."""
    warmth_per_day = np.clip(weather.average_temperature - base, 0, None)
    return (warmth_per_day * days).sum(axis=1)


def maize_heat_units_per_day(tmax: np.ndarray, tmin: np.ndarray) -> np.ndarray:
    """Ontario (crop) heat units for one day, from that day's high and low in °C.

    The day part peaks at about 30 °C and counts nothing below 10 °C.
    The night part counts nothing below 4.4 °C.
    """
    above_10 = np.clip(tmax - 10, 0, None)
    day_part = np.clip(3.33 * above_10 - 0.084 * above_10**2, 0, None)
    night_part = 1.8 * np.clip(tmin - 4.4, 0, None)
    return (day_part + night_part) / 2


@cache
def monthly_average_correction() -> np.ndarray:
    """Heat units a day to add to a figure worked out from monthly averages, by month.

    The formula is meant for daily temperatures and we have monthly averages, which
    give a slightly different answer. In April and October averages hide the odd
    warm day, so they come out low. In summer they come out slightly high. We
    measure the average gap in three seasons of daily model data across all
    locations, and correct for it. Other months are left alone.
    """
    sample = daily_sample()
    location_columns = sample.columns.difference(["variable", "year", "month", "day"])
    by_day = sample.set_index(["year", "month", "day"])
    tmax = by_day.loc[by_day.variable == "tmax_c", location_columns]
    tmin = by_day.loc[by_day.variable == "tmin_c", location_columns]

    def monthly_mean(table):
        return table.groupby(["year", "month"]).mean()

    from_days = monthly_mean(maize_heat_units_per_day(tmax, tmin))
    from_averages = maize_heat_units_per_day(monthly_mean(tmax), monthly_mean(tmin))
    gap_by_month = (from_days - from_averages).mean(axis=1).groupby("month").mean()

    correction = np.zeros(12)
    correction[gap_by_month.index - 1] = gap_by_month
    return correction


def maize_heat_units(weather: Weather, days: np.ndarray) -> np.ndarray:
    """Maize heat units added up over the given days, for each year."""
    per_day = maize_heat_units_per_day(weather.tmax, weather.tmin)
    return ((per_day + monthly_average_correction()) * days).sum(axis=1)


def average_temperature(weather: Weather, days: np.ndarray) -> np.ndarray:
    """Average temperature over the given days, in °C, for each year."""
    return (weather.average_temperature * days).sum(axis=1) / days.sum()


def season_warmth(measure: str, weather: Weather, days: np.ndarray) -> np.ndarray:
    """Work out the measure named in a crop rule, for each year."""
    match measure:
        case "maize heat units":
            return maize_heat_units(weather, days)
        case "day degrees above 6 °C":
            return day_degrees(weather, SUNFLOWER_BASE_TEMPERATURE, days)
        case "average temperature":
            return average_temperature(weather, days)
    raise ValueError(f"Unknown measure of warmth: {measure!r}")


def day_degrees_above_zero(weather: Weather, months: slice) -> np.ndarray:
    """Day degrees above 0 °C over whole months, for each year."""
    days = np.zeros(12)
    days[months] = DAYS_IN_MONTH[months]
    return day_degrees(weather, 0, days)
