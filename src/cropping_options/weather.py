"""Load the weather, and build the weather for a future period.

The future is recorded weather, shifted. For each month we take the change in
the climate model between 2006-2025 and the later period, then apply that change
to every recorded year. This keeps the real year-to-year ups and downs and
avoids treating a climate model as a weather forecast.
"""

from dataclasses import dataclass
from functools import cache

import numpy as np
import pandas as pd

from cropping_options.settings import (
    FUTURE_PERIODS,
    RECORDED_YEARS,
    WEATHER_FOLDER,
    Future,
)


@dataclass(frozen=True)
class Weather:
    """Monthly weather at one place: one row per year, one column per month."""

    tmax: np.ndarray  # average daily maximum, °C
    tmin: np.ndarray  # average daily minimum, °C
    rain: np.ndarray  # monthly total, mm

    @property
    def average_temperature(self) -> np.ndarray:
        return (self.tmax + self.tmin) / 2


@cache
def _load(name: str) -> pd.DataFrame:
    return pd.read_csv(WEATHER_FOLDER / f"{name}.csv.gz", dtype={"run": str})


@cache
def _recorded_table() -> pd.DataFrame:
    return _load("recorded-monthly").set_index(["variable", "year", "month"]).sort_index()


@cache
def _projected_table(name: str = "projected-monthly") -> pd.DataFrame:
    keys = ["emissions", "run", "variable", "year", "month"]
    return _load(name).set_index(keys).sort_index()


def daily_sample() -> pd.DataFrame:
    """Daily temperatures for three growing seasons, used to calibrate heat units."""
    return _load("projected-daily-sample")


def recorded(location: str) -> Weather:
    """Recorded weather at a location for 2006 to 2025."""

    def years_by_months(variable: str) -> np.ndarray:
        return _recorded_table().loc[variable, location].to_numpy().reshape(-1, 12)

    return Weather(
        tmax=years_by_months("tmax_c"),
        tmin=years_by_months("tmin_c"),
        rain=years_by_months("rain_mm"),
    )


def projected_variable(
    location: str, future: Future, variable: str, years: tuple[int, int], table: str
) -> np.ndarray:
    """One projected variable: one row per year, one column per month."""
    first, last = years
    values = _projected_table(table).loc[(future.emissions, future.run, variable), location]
    return values.loc[first:last].to_numpy().reshape(-1, 12)


def projected(location: str, future: Future, years: tuple[int, int]) -> Weather:
    """The climate model's own weather, used for changes and for checks."""

    def years_by_months(variable: str) -> np.ndarray:
        return projected_variable(location, future, variable, years, "projected-monthly")

    return Weather(
        tmax=years_by_months("tmax_c"),
        tmin=years_by_months("tmin_c"),
        rain=years_by_months("rain_mm"),
    )


def shift(weather: Weather, before: Weather, after: Weather) -> Weather:
    """Apply the change between two model periods to recorded weather.

    Temperature change is added. Rainfall change is a proportion, so that
    rainfall can never fall below zero.
    """
    return Weather(
        tmax=weather.tmax + after.tmax.mean(axis=0) - before.tmax.mean(axis=0),
        tmin=weather.tmin + after.tmin.mean(axis=0) - before.tmin.mean(axis=0),
        rain=weather.rain * after.rain.mean(axis=0) / before.rain.mean(axis=0),
    )


def future_weather(location: str, future: Future, period: str) -> Weather:
    """Twenty years of weather for a future period, such as "around 2046"."""
    return shift(
        recorded(location),
        before=projected(location, future, RECORDED_YEARS),
        after=projected(location, future, FUTURE_PERIODS[period]),
    )
