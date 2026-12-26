"""Read the crop rules and soils from `rules/`, and apply them to some weather."""

import tomllib
from dataclasses import dataclass
from functools import cache
from typing import Protocol

import numpy as np

from cropping_options.settings import APRIL_TO_SEPTEMBER, JANUARY_TO_JUNE, RULES_FOLDER
from cropping_options.warmth import day_degrees_above_zero, days_in_season, season_warmth
from cropping_options.weather import Weather

SUITS, POSSIBLE, UNSUITABLE = "Suits", "Possible", "Unsuitable"
RATINGS = (SUITS, POSSIBLE, UNSUITABLE)


@dataclass(frozen=True)
class Soil:
    """An example soil, described by how much water each layer gives a crop."""

    name: str
    short_name: str
    topsoil_share: float
    subsoil_share: float
    deep_easily_available_share: float
    rooting: dict[str, dict[str, float]]  # layer thickness in mm, by crop

    def water_supplied(self, crop: str) -> float:
        """Water in mm that this soil can give the crop."""
        layers = self.rooting[crop]
        return (
            layers["topsoil_mm"] * self.topsoil_share
            + layers["subsoil_mm"] * self.subsoil_share
            + layers["deep_mm"] * self.deep_easily_available_share
        )


@dataclass(frozen=True)
class Evidence:
    """What a reader needs to judge a rule."""

    in_words: str
    evidence: str
    sources: list[dict[str, str]]
    status: str


class Rule(Protocol):
    """What every kind of crop rule offers."""

    crop: str
    about: Evidence
    uses_soil: bool

    def rate(self, weather: Weather, soil: Soil) -> str: ...


@dataclass(frozen=True)
class CutOff:
    """A level of warmth, and the share of years that must reach it."""

    at_least: float
    share_of_years: float

    def is_met(self, warmth: np.ndarray) -> bool:
        return bool((warmth >= self.at_least).mean() >= self.share_of_years)


@dataclass(frozen=True)
class WarmthRule:
    """Is the growing season warm enough, in enough years?"""

    crop: str
    about: Evidence
    measure: str
    season: dict[str, str]
    suits: CutOff
    possible: CutOff
    uses_soil = False

    def warmth(self, weather: Weather) -> np.ndarray:
        """The rule's measure of warmth, for each year."""
        return season_warmth(self.measure, weather, days_in_season(**self.season))

    def rate(self, weather: Weather, soil: Soil) -> str:
        warmth = self.warmth(weather)
        if self.suits.is_met(warmth):
            return SUITS
        if self.possible.is_met(warmth):
            return POSSIBLE
        return UNSUITABLE


@dataclass(frozen=True)
class WaterRule:
    """Does the soil hold enough water to carry the crop through an average summer?"""

    crop: str
    about: Evidence
    need: dict[str, float]
    suits_if_shortfall_up_to_mm: float
    possible_if_shortfall_up_to_mm: float
    minimum_spring_warmth: float | None = None
    uses_soil = True

    def water_needed(self, weather: Weather) -> float:
        """Water in mm the crop needs from the soil in an average summer."""
        rain = weather.rain[:, APRIL_TO_SEPTEMBER].sum(axis=1).mean()
        warmth = day_degrees_above_zero(weather, APRIL_TO_SEPTEMBER).mean()
        need = (
            self.need["constant"]
            - self.need["rain_factor"] * np.log10(rain)
            + self.need["warmth_factor"] * warmth
        )
        return max(need, 0)

    def shortfall(self, weather: Weather, soil: Soil) -> float:
        """How far the soil falls short of the crop's need, in mm. Negative is spare."""
        return self.water_needed(weather) - soil.water_supplied(self.crop)

    def is_too_cold(self, weather: Weather) -> bool:
        if self.minimum_spring_warmth is None:
            return False
        spring_warmth = day_degrees_above_zero(weather, JANUARY_TO_JUNE).mean()
        return bool(spring_warmth < self.minimum_spring_warmth)

    def rate(self, weather: Weather, soil: Soil) -> str:
        if self.is_too_cold(weather):
            return UNSUITABLE
        shortfall = self.shortfall(weather, soil)
        if shortfall <= self.suits_if_shortfall_up_to_mm:
            return SUITS
        if shortfall <= self.possible_if_shortfall_up_to_mm:
            return POSSIBLE
        return UNSUITABLE


def _build_rule(entry: dict) -> WarmthRule | WaterRule:
    entry = dict(entry)
    kind = entry.pop("kind")
    about = Evidence(**{key: entry.pop(key) for key in Evidence.__dataclass_fields__})
    if kind == "warmth":
        cut_offs = {name: CutOff(**entry.pop(name)) for name in ("suits", "possible")}
        return WarmthRule(about=about, **entry, **cut_offs)
    if kind == "water":
        return WaterRule(about=about, **entry)
    raise ValueError(f"Unknown kind of rule for {entry['crop']}: {kind!r}")


@cache
def load_rules() -> list[WarmthRule | WaterRule]:
    """Every crop rule, in the order of `rules/crop-rules.toml`."""
    entries = tomllib.loads((RULES_FOLDER / "crop-rules.toml").read_text())["rule"]
    return [_build_rule(entry) for entry in entries]


@cache
def load_soils() -> dict[str, Soil]:
    """The example soils by short name: "medium" (clay loam) and "light" (loamy sand)."""
    contents = tomllib.loads((RULES_FOLDER / "soils.toml").read_text())
    soils = [Soil(**entry, rooting=contents["rooting"]) for entry in contents["soil"]]
    return {soil.short_name: soil for soil in soils}
