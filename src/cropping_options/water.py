"""How dry the summer gets, and how much irrigation crops would want.

"Dryness" here is what soil scientists call the potential soil moisture deficit:
how far short of water well-watered grass would be at the driest point of the
year, in mm.

Evaporation is worked out in two steps. The Hargreaves formula needs only
temperature, so it works for every future. It is then scaled to match the fuller
Penman-Monteith formula, which also needs sun, humidity and wind.
Formula numbers below refer to the FAO guide, "Crop evapotranspiration"
(Irrigation and Drainage Paper 56): https://www.fao.org/4/x0490e/x0490e00.htm
"""

import tomllib
from dataclasses import dataclass
from functools import cache

import numpy as np

from cropping_options.settings import (
    APRIL_TO_SEPTEMBER,
    CALIBRATION_FUTURE,
    DAYS_IN_MONTH,
    LOCATIONS,
    RECORDED_YEARS,
    RULES_FOLDER,
)
from cropping_options.weather import Weather, projected, projected_variable

# Day of the year in the middle of each month.
MID_MONTH_DAY = np.array([15, 46, 75, 105, 136, 166, 197, 228, 258, 289, 319, 350])

MJ_TO_MM = 0.408  # mm of water evaporated by 1 MJ/m² of energy
WATTS_TO_MJ_A_DAY = 0.0864
PSYCHROMETRIC_CONSTANT = 0.0665  # kPa/°C, near sea level
GRASS_REFLECTION = 0.23  # share of sunlight that grass reflects


def sunlight_above_atmosphere(latitude: float) -> np.ndarray:
    """Sunlight reaching the top of the atmosphere, MJ/m² a day, by month (FAO 21)."""
    angle_of_year = 2 * np.pi * MID_MONTH_DAY / 365
    distance = 1 + 0.033 * np.cos(angle_of_year)
    tilt = 0.409 * np.sin(angle_of_year - 1.39)
    lat = np.radians(latitude)
    sunset = np.arccos(-np.tan(lat) * np.tan(tilt))
    return (
        (24 * 60 / np.pi)
        * 0.082
        * distance
        * (sunset * np.sin(lat) * np.sin(tilt) + np.cos(lat) * np.cos(tilt) * np.sin(sunset))
    )


def hargreaves_evaporation(weather: Weather, latitude: float) -> np.ndarray:
    """Evaporation from grass in mm a month, from temperature alone (FAO 52)."""
    warmth = np.clip(weather.average_temperature + 17.8, 0, None)
    day_night_range = np.clip(weather.tmax - weather.tmin, 0, None)
    sunlight = sunlight_above_atmosphere(latitude) * MJ_TO_MM
    return 0.0023 * sunlight * warmth * np.sqrt(day_night_range) * DAYS_IN_MONTH


def _saturation_vapour_pressure(temperature: np.ndarray) -> np.ndarray:
    """Most water vapour the air can hold, in kPa (FAO 11)."""
    return 0.6108 * np.exp(17.27 * temperature / (temperature + 237.3))


def penman_monteith_evaporation(
    weather: Weather,
    sunshine: np.ndarray,
    humidity: np.ndarray,
    wind_at_10m: np.ndarray,
    latitude: float,
) -> np.ndarray:
    """Evaporation from grass in mm a month, from all the weather (FAO 6).

    Sunshine is in W/m², humidity in percent and wind in m/s.
    """
    temperature = weather.average_temperature
    wind_at_2m = wind_at_10m * 4.87 / np.log(67.8 * 10 - 5.42)  # FAO 47

    # How thirsty the air is.
    vapour_limit = (
        _saturation_vapour_pressure(weather.tmax) + _saturation_vapour_pressure(weather.tmin)
    ) / 2
    vapour = vapour_limit * np.clip(humidity, 0, 100) / 100
    slope = 4098 * _saturation_vapour_pressure(temperature) / (temperature + 237.3) ** 2  # FAO 13

    # Energy gained from the sun, less heat lost to the sky (FAO 37 to 39).
    incoming = sunshine * WATTS_TO_MJ_A_DAY
    clear_sky = 0.75 * sunlight_above_atmosphere(latitude)
    cloudiness = 1.35 * np.clip(incoming / clear_sky, 0.25, 1) - 0.35
    heat_radiated = 4.903e-9 * ((weather.tmax + 273.16) ** 4 + (weather.tmin + 273.16) ** 4) / 2
    heat_lost = heat_radiated * (0.34 - 0.14 * np.sqrt(vapour)) * cloudiness
    energy = (1 - GRASS_REFLECTION) * incoming - heat_lost

    from_energy = MJ_TO_MM * slope * energy
    from_dry_air = (
        PSYCHROMETRIC_CONSTANT * 900 / (temperature + 273) * wind_at_2m * (vapour_limit - vapour)
    )
    per_day = (from_energy + from_dry_air) / (
        slope + PSYCHROMETRIC_CONSTANT * (1 + 0.34 * wind_at_2m)
    )
    return np.clip(per_day, 0, None) * DAYS_IN_MONTH


def evaporation_scaling(location: str, years: tuple[int, int] = RECORDED_YEARS) -> float:
    """Penman-Monteith evaporation divided by Hargreaves, April to September.

    Worked out from the one future that has sun, humidity and wind.
    """
    latitude, _ = LOCATIONS[location]
    weather = projected(location, CALIBRATION_FUTURE, years)

    def extra(variable: str) -> np.ndarray:
        table = "projected-sun-humidity-wind"
        return projected_variable(location, CALIBRATION_FUTURE, variable, years, table)

    full = penman_monteith_evaporation(
        weather,
        sunshine=extra("sunshine_w_m2"),
        humidity=extra("humidity_percent"),
        wind_at_10m=extra("wind_10m_m_s"),
        latitude=latitude,
    )
    simple = hargreaves_evaporation(weather, latitude)

    def growing_season(monthly: np.ndarray) -> float:
        return monthly[:, APRIL_TO_SEPTEMBER].sum(axis=1).mean()

    return growing_season(full) / growing_season(simple)


def driest_point(evaporation: np.ndarray, rain: np.ndarray) -> np.ndarray:
    """The largest shortage of water reached in each year, in mm.

    Each year starts with wet soil. Every month adds evaporation and takes off
    rain. The shortage cannot go below zero, because extra rain drains away.
    """
    shortage = np.zeros(len(rain))
    largest = np.zeros(len(rain))
    for month in range(12):
        shortage = np.clip(shortage + evaporation[:, month] - rain[:, month], 0, None)
        largest = np.maximum(largest, shortage)
    return largest


def average_dryness(location: str, weather: Weather) -> float:
    """Average over the years of each year's driest point, in mm."""
    latitude, _ = LOCATIONS[location]
    evaporation = hargreaves_evaporation(weather, latitude) * evaporation_scaling(location)
    return driest_point(evaporation, weather.rain).mean()


@dataclass(frozen=True)
class IrrigationTable:
    """The published irrigation needs, by dryness band (see rules/irrigation-need.toml)."""

    band_edges_mm: list[float]
    need_mm: dict[str, list[int]]

    def need(self, crop: str, dryness: float) -> int:
        """Irrigation need in mm for a crop at this dryness."""
        band = int(np.searchsorted(self.band_edges_mm, dryness, side="right"))
        return self.need_mm[crop][band]

    def is_off_the_scale(self, dryness: float) -> bool:
        """True if the place is drier than the published table covers."""
        return dryness > self.band_edges_mm[-1]


@cache
def load_irrigation_table() -> IrrigationTable:
    return IrrigationTable(**tomllib.loads((RULES_FOLDER / "irrigation-need.toml").read_text()))
