"""Write the answers behind the "Your land" chooser on the first web page.

The chooser has to answer at once, on a phone, with no server. So every possible
answer is worked out here in advance and written into the page. The page's
script (`your-land.js`) only picks out the right one: it does no sums.
"""

import json
from pathlib import Path

from cropping_options.results import FUTURES_THAT_MUST_AGREE, PERIODS, Case, weather_cases
from cropping_options.rules import (
    RATINGS,
    CropRule,
    DrySummerCheck,
    Field,
    Irrigation,
    Soil,
    WarmthCheck,
    load_irrigation_choices,
    load_rules,
    load_soils,
)
from cropping_options.settings import LOCATIONS, TABLES_FOLDER
from cropping_options.water import average_dryness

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


def key_figure(rule: CropRule, fields: list[Field]) -> str:
    """The figures behind a rating, in words: one figure now, or a range across futures."""
    figures = []
    if warmth_check := rule.find(WarmthCheck):
        figures.append(_warmth_figure(warmth_check, fields))
    if dry_summer := rule.find(DrySummerCheck):
        before = [round(dry_summer.shortfall_before_irrigation(field)) for field in fields]
        after = [round(dry_summer.shortfall(field)) for field in fields]
        figure = _water_figure(before)
        if after != before:
            if max(after) == 0:
                figure += ", and irrigation makes that up"
            else:
                up_to = "up to " if len(fields) > 1 else ""
                figure += f", or {up_to}{max(after)} mm after irrigation"
        figures.append(figure)
    return "; ".join(figures)


def _warmth_figure(check: WarmthCheck, fields: list[Field]) -> str:
    unit = UNITS[check.measure]
    places = 1 if unit == "°C" else 0
    averages = [check.warmth(field.weather).mean() for field in fields]
    low, high = (f"{value:,.{places}f}" for value in (min(averages), max(averages)))
    if len(fields) > 1:
        return f"averages {low} to {high} {unit}, depending on the future"
    warmth = check.warmth(fields[0].weather)
    good_years = (warmth >= check.suits.at_least).sum()
    return (
        f"averages {low} {unit}, and {good_years} of the last {len(warmth)} years "
        f"reached {check.suits.at_least:,}"
    )


def held_back_by(rule: CropRule, fields: list[Field]) -> str:
    """The problems behind a rating that is not "Suits", in at least half the futures."""
    problems = [problem for field in fields for problem in rule.held_back_by(field)]
    common = [p for p in dict.fromkeys(problems) if problems.count(p) >= len(fields) / 2]
    return ", ".join(common[:-1]) + " and " * (len(common) > 1) + "".join(common[-1:])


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
    """Every rating, vote and reason at one location, by soil, irrigation, crop and period."""
    by_period: dict[str, list[Case]] = {period: [] for period in PERIODS}
    for case in weather_cases(location):
        by_period[case.period].append(case)

    def cell(rule: CropRule, soil: Soil, irrigation: Irrigation, cases: list[Case]) -> dict:
        fields = [Field(case.weather, case.wet_days, soil, irrigation) for case in cases]
        ratings = [rule.rate(field) for field in fields]
        return split_vote(ratings) | {
            "heldBackBy": held_back_by(rule, fields),
            "figure": key_figure(rule, fields),
            "score": score(ratings),
        }

    def whole_range(values: list[float]) -> list[int]:
        return [round(min(values)), round(max(values))]

    ratings = {
        soil.short_name: {
            irrigation.short_name: {
                slug(rule.crop): [
                    cell(rule, soil, irrigation, cases) for cases in by_period.values()
                ]
                for rule in load_rules()
            }
            for irrigation in load_irrigation_choices().values()
        }
        for soil in load_soils().values()
    }
    return {
        "ratings": ratings,
        "dryness": [
            whole_range([average_dryness(location, case.weather) for case in cases])
            for cases in by_period.values()
        ],
        "wetDays": [whole_range([case.wet_days for case in cases]) for cases in by_period.values()],
    }


def chooser_data() -> dict:
    """Everything the page's script needs."""
    crops = [
        {
            "slug": slug(rule.crop),
            "name": rule.crop,
            "rule": rule.about.in_words,
            "evidence": rule.about.evidence,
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
