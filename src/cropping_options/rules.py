"""Read the crop rules, soils and irrigation choices from `rules/`, and apply them.

Each crop is put through several checks, such as "is it warm enough?" and "is the
ground too wet?". Its rating is the worst of them, because one serious problem is
enough to stop a crop.
"""

import tomllib
from dataclasses import dataclass
from functools import cache
from typing import Protocol

import numpy as np

from cropping_options.settings import APRIL_TO_SEPTEMBER, JANUARY_TO_JUNE, RULES_FOLDER
from cropping_options.warmth import day_degrees_above_zero, days_in_season, season_warmth
from cropping_options.weather import Weather
from cropping_options.wet_ground import load_wet_ground_table

SUITS, POSSIBLE, UNSUITABLE = "Suits", "Possible", "Unsuitable"
RATINGS = (SUITS, POSSIBLE, UNSUITABLE)  # best to worst


@dataclass(frozen=True)
class Soil:
    """An example soil: how much water each layer gives a crop, and how it drains."""

    name: str
    short_name: str
    texture_group: str
    coarse_subsoil: bool
    topsoil_share: float
    subsoil_share: float
    deep_easily_available_share: float
    rooting: dict[str, dict[str, float]]  # layer thickness in mm, for wheat and potatoes

    def water_supplied(self, rooting_like: str) -> float:
        """Water in mm that this soil can give a crop that roots like wheat or potatoes."""
        layers = self.rooting[rooting_like]
        return (
            layers["topsoil_mm"] * self.topsoil_share
            + layers["subsoil_mm"] * self.subsoil_share
            + layers["deep_mm"] * self.deep_easily_available_share
        )


@dataclass(frozen=True)
class Irrigation:
    """An irrigation choice, by how much of a summer shortage it makes up."""

    name: str
    short_name: str
    covers_mm: float


@dataclass(frozen=True)
class Field:
    """Everything about a piece of land that the checks look at."""

    weather: Weather
    wet_days: float  # days a year the soil is full of water, see wet_ground.py
    soil: Soil
    irrigation: Irrigation


@dataclass(frozen=True)
class Evidence:
    """What a reader needs to judge a rule."""

    in_words: str
    evidence: str
    sources: list[dict[str, str]]
    status: str


class Check(Protocol):
    """What every check offers."""

    problem: str  # what to tell the reader when this check holds a crop back

    def rate(self, field: Field) -> str: ...


@dataclass(frozen=True)
class CutOff:
    """A level of warmth, and the share of years that must reach it."""

    at_least: float
    share_of_years: float

    def is_met(self, warmth: np.ndarray) -> bool:
        return bool((warmth >= self.at_least).mean() >= self.share_of_years)


@dataclass(frozen=True)
class WarmthCheck:
    """Is the growing season warm enough, in enough years?"""

    measure: str
    season: dict[str, str]
    suits: CutOff
    possible: CutOff
    problem = "too little warmth"

    def warmth(self, weather: Weather) -> np.ndarray:
        """The check's measure of warmth, for each year."""
        return season_warmth(self.measure, weather, days_in_season(**self.season))

    def rate(self, field: Field) -> str:
        warmth = self.warmth(field.weather)
        if self.suits.is_met(warmth):
            return SUITS
        if self.possible.is_met(warmth):
            return POSSIBLE
        return UNSUITABLE


@dataclass(frozen=True)
class ColdSpringCheck:
    """Is January to June warm enough, on average?"""

    minimum_day_degrees: float
    problem = "a cold spring"

    def rate(self, field: Field) -> str:
        spring_warmth = day_degrees_above_zero(field.weather, JANUARY_TO_JUNE).mean()
        return UNSUITABLE if spring_warmth < self.minimum_day_degrees else SUITS


@dataclass(frozen=True)
class DrySummerCheck:
    """Do the soil and any irrigation carry the crop through an average summer?"""

    sum: str  # which of the guidelines' sums to use, "wheat" or "potatoes"
    need: dict[str, float]
    suits_if_shortfall_up_to_mm: float
    possible_if_shortfall_up_to_mm: float
    problem = "dry soil in summer"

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

    def shortfall_before_irrigation(self, field: Field) -> float:
        """How far the soil falls short of the crop's need, in mm. Negative is spare."""
        return self.water_needed(field.weather) - field.soil.water_supplied(self.sum)

    def shortfall(self, field: Field) -> float:
        """What is still missing after irrigation. Irrigation only makes up a shortage."""
        before = self.shortfall_before_irrigation(field)
        return before if before <= 0 else max(before - field.irrigation.covers_mm, 0)

    def rate(self, field: Field) -> str:
        shortfall = self.shortfall(field)
        if shortfall <= self.suits_if_shortfall_up_to_mm:
            return SUITS
        if shortfall <= self.possible_if_shortfall_up_to_mm:
            return POSSIBLE
        return UNSUITABLE


@dataclass(frozen=True)
class SoilTypeCheck:
    """Is the soil within the range advised for the crop?"""

    less_suited_soils: tuple[str, ...]
    problem = "a less suitable soil"

    def rate(self, field: Field) -> str:
        return POSSIBLE if field.soil.short_name in self.less_suited_soils else SUITS


@dataclass(frozen=True)
class WetGroundCheck:
    """Is the ground dry enough, for long enough, to work without harm?"""

    problem = "wet ground"

    def rate(self, field: Field) -> str:
        soil = field.soil
        return load_wet_ground_table().rating(
            soil.texture_group, soil.coarse_subsoil, field.wet_days
        )


@dataclass(frozen=True)
class CropRule:
    """All the checks for one crop, with the evidence behind them."""

    crop: str
    about: Evidence
    checks: tuple[Check, ...]

    def rate(self, field: Field) -> str:
        """The worst rating that any check gives."""
        return max((check.rate(field) for check in self.checks), key=RATINGS.index)

    def held_back_by(self, field: Field) -> list[str]:
        """The problems behind the rating. Empty if the crop suits."""
        rating = self.rate(field)
        if rating == SUITS:
            return []
        return [check.problem for check in self.checks if check.rate(field) == rating]

    def find(self, kind: type) -> Check | None:
        """This crop's check of one kind, if it has one."""
        return next((check for check in self.checks if isinstance(check, kind)), None)


def _build_rule(entry: dict, water_need: dict[str, dict[str, float]]) -> CropRule:
    entry = dict(entry)
    crop = entry.pop("crop")
    about = Evidence(**{key: entry.pop(key) for key in Evidence.__dataclass_fields__})
    checks: list[Check] = []
    if warmth := entry.pop("warmth", None):
        cut_offs = {name: CutOff(**warmth.pop(name)) for name in ("suits", "possible")}
        checks.append(WarmthCheck(**warmth, **cut_offs))
    if cold_spring := entry.pop("cold_spring", None):
        checks.append(ColdSpringCheck(**cold_spring))
    if dry_summer := entry.pop("dry_summer", None):
        checks.append(DrySummerCheck(need=water_need[dry_summer["sum"]], **dry_summer))
    if less_suited := entry.pop("less_suited_soils", None):
        checks.append(SoilTypeCheck(tuple(less_suited)))
    checks.append(WetGroundCheck())
    if entry:
        raise ValueError(f"Unknown settings in the rule for {crop}: {', '.join(entry)}")
    return CropRule(crop, about, tuple(checks))


@cache
def load_rules() -> list[CropRule]:
    """Every crop rule, in the order of `rules/crop-rules.toml`."""
    contents = tomllib.loads((RULES_FOLDER / "crop-rules.toml").read_text())
    return [_build_rule(entry, contents["water_need"]) for entry in contents["rule"]]


@cache
def load_soils() -> dict[str, Soil]:
    """The example soils by short name: "light", "medium" and "heavy"."""
    contents = tomllib.loads((RULES_FOLDER / "soils.toml").read_text())
    soils = [Soil(**entry, rooting=contents["rooting"]) for entry in contents["soil"]]
    return {soil.short_name: soil for soil in soils}


@cache
def load_irrigation_choices() -> dict[str, Irrigation]:
    """The irrigation choices by short name: "none", "some" and "plenty"."""
    contents = tomllib.loads((RULES_FOLDER / "irrigation-choices.toml").read_text())
    return {entry["short_name"]: Irrigation(**entry) for entry in contents["choice"]}
