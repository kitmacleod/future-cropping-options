"""Write the answers behind the "Your land" chooser on the first web page.

The chooser has to answer at once, on a phone, with no server. So every possible
answer is worked out here in advance and written into the page. The page's
script (`your-land.js`) only picks out the right one: it does no sums.
"""

import json
from pathlib import Path

import numpy as np

from cropping_options.results import FUTURES_THAT_MUST_AGREE, PERIODS, weather_cases
from cropping_options.rules import RATINGS, Soil, WarmthRule, WaterRule, load_rules, load_soils
from cropping_options.settings import LOCATIONS, TABLES_FOLDER
from cropping_options.water import average_dryness
from cropping_options.weather import Weather

FILE_NAME = "your-land-data.html"

# How the choices are worded for a farmer.
COUNTIES = {
    "England": {
        "Cambridgeshire": "Cambridgeshire",
        "Cheshire": "Cheshire",
        "Devon": "Devon",
        "Herefordshire": "Herefordshire",
        "Kent": "Kent",
        "Norfolk": "Norfolk",
        "Vale of York": "North Yorkshire (Vale of York)",
    },
    "Scotland": {
        "Aberdeenshire": "Aberdeenshire",
        "Ayrshire": "Ayrshire",
        "East Lothian": "East Lothian",
    },
    "Wales": {
        "Pembrokeshire": "Pembrokeshire",
        "Vale of Glamorgan": "Vale of Glamorgan",
    },
}

UNITS = {
    "maize heat units": "heat units",
    "day degrees above 6 °C": "day degrees",
    "average temperature": "°C",
}

Rule = WarmthRule | WaterRule


def slug(crop: str) -> str:
    """The crop's name as used in web links, such as "winter-wheat"."""
    return crop.lower().replace(" ", "-")


def split_vote(ratings: list[str]) -> dict[str, str]:
    """The agreed rating and, for future periods, how the 8 futures voted."""
    if len(ratings) == 1:
        return {"rating": ratings[0], "vote": ""}
    counts = {rating: ratings.count(rating) for rating in RATINGS if rating in ratings}
    winner = max(counts, key=lambda rating: counts[rating])
    if counts[winner] >= FUTURES_THAT_MUST_AGREE:
        return {"rating": winner, "vote": f"{counts[winner]} of {len(ratings)} futures"}
    votes = ", ".join(f"{count} {rating.lower()}" for rating, count in counts.items())
    return {"rating": "Too close to call", "vote": votes}


def key_figure(rule: Rule, weathers: list[Weather], soil: Soil) -> str:
    """What the rating turned on, in words: one figure now, or a range across futures."""
    if isinstance(rule, WaterRule):
        return _water_figure([round(rule.shortfall(weather, soil)) for weather in weathers])

    unit = UNITS[rule.measure]
    places = 1 if unit == "°C" else 0
    averages = [rule.warmth(weather).mean() for weather in weathers]
    low, high = (f"{value:,.{places}f}" for value in (min(averages), max(averages)))
    if len(weathers) > 1:
        return f"averages {low} to {high} {unit}, depending on the future"
    warmth = rule.warmth(weathers[0])
    good_years = (warmth >= rule.suits.at_least).sum()
    return (
        f"averages {low} {unit}. {good_years} of the last {len(warmth)} years "
        f"reached {rule.suits.at_least:,}"
    )


def _water_figure(shortfalls: list[int]) -> str:
    """Shortfalls in words. A negative shortfall is water to spare."""
    low, high = min(shortfalls), max(shortfalls)
    if low == high:
        return f"soil water is {abs(low)} mm {'short' if low > 0 else 'to spare'}"
    if low >= 0:
        return f"soil water is {low} to {high} mm short"
    if high <= 0:
        return f"soil water is {-high} to {-low} mm to spare"
    return f"soil water is between {high} mm short and {-low} mm to spare"


def score(ratings: list[str]) -> float:
    """Average rating, from 0 (all unsuitable) to 2 (all suit), to tell better from worse."""
    points = {"Suits": 2, "Possible": 1, "Unsuitable": 0}
    return sum(points[rating] for rating in ratings) / len(ratings)


def answers_for(location: str) -> dict:
    """Every rating, vote and key figure at one location, by soil, crop and period."""
    by_period: dict[str, list[Weather]] = {period: [] for period in PERIODS}
    for period, _, weather in weather_cases(location):
        by_period[period].append(weather)

    def cell(rule: Rule, soil: Soil, weathers: list[Weather]) -> dict:
        ratings = [rule.rate(weather, soil) for weather in weathers]
        figure = key_figure(rule, weathers, soil)
        return split_vote(ratings) | {"figure": figure, "score": score(ratings)}

    ratings = {
        soil.short_name: {
            slug(rule.crop): [cell(rule, soil, weathers) for weathers in by_period.values()]
            for rule in load_rules()
        }
        for soil in load_soils().values()
    }
    dryness = [
        [round(average_dryness(location, weather)) for weather in by_period[period]]
        for period in PERIODS
    ]
    return {"ratings": ratings, "dryness": [[int(np.min(d)), int(np.max(d))] for d in dryness]}


def chooser_data() -> dict:
    """Everything the page's script needs."""
    crops = [
        {
            "slug": slug(rule.crop),
            "name": rule.crop,
            "rule": rule.about.in_words,
            "evidence": rule.about.evidence,
            "usesSoil": rule.uses_soil,
        }
        for rule in load_rules()
    ]
    return {
        "counties": COUNTIES,
        "crops": crops,
        "answers": {location: answers_for(location) for location in LOCATIONS},
    }


def write_chooser_data(folder: Path = TABLES_FOLDER) -> None:
    """Write the data as a block that the page can include and read without a download."""
    data = json.dumps(chooser_data(), ensure_ascii=False, separators=(",", ":"))
    script = f'<script type="application/json" id="your-land-data">{data}</script>'
    (folder / FILE_NAME).write_text(f"```{{=html}}\n{script}\n```\n")
