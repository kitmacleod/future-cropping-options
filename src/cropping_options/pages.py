"""Write the tables that the web pages include, as Markdown in `_tables/`.

Every number in a results table, and every number in the worked examples on the
Methodology page, is written here from the results. None is typed by hand.
"""

from collections.abc import Iterable, Sequence
from pathlib import Path

import pandas as pd

from cropping_options.results import NOW, agreement
from cropping_options.rules import (
    Soil,
    WarmthRule,
    WaterRule,
    load_rules,
    load_soils,
)
from cropping_options.settings import (
    APRIL_TO_SEPTEMBER,
    FUTURES,
    LOCATIONS,
    RECORDED_YEARS,
    TABLES_FOLDER,
)
from cropping_options.warmth import day_degrees_above_zero, monthly_average_correction
from cropping_options.water import evaporation_scaling, hargreaves_evaporation
from cropping_options.weather import future_weather, recorded

Rule = WarmthRule | WaterRule

MONTHS = "January February March April May June July August September October November December"

RATING_TABLES = {NOW: "now", "next 10 years": "next10", "around 2046": "2046"}
RATING_STYLES = {
    "Suits": "r-suits",
    "Possible": "r-possible",
    "Unsuitable": "r-unsuitable",
    "Too close": "r-close",
}

# The results tables on the web pages use this soil for wheat and potatoes.
SOIL_SHOWN = "medium"

# The worked examples on the Methodology page.
EXAMPLE_LOCATION = "Norfolk"
EXAMPLE_WARMTH_CROP = "Soya"
EXAMPLE_PERIOD = "next 10 years"
EXAMPLE_WATER_CROP = "Winter wheat"


def markdown_table(headings: Sequence[str], rows: Iterable[Sequence[object]]) -> str:
    """A Markdown table as text."""
    lines = [headings, ["---"] * len(headings), *rows]
    return "".join("| " + " | ".join(str(cell) for cell in line) + " |\n" for line in lines)


def coloured(rating: str) -> str:
    """A rating wrapped in the style that colours it on the page."""
    style = next(style for start, style in RATING_STYLES.items() if rating.startswith(start))
    return f"[{rating}]{{.{style}}}"


def ratings_table(ratings: pd.DataFrame, period: str) -> str:
    """Location by crop, for one period, on the soil the pages show."""
    shown = ratings[
        (ratings.period == period) & ratings.soil.isin(["any", load_soils()[SOIL_SHOWN].name])
    ]
    summary = shown.groupby(["location", "crop"]).rating.apply(agreement)
    crops = [rule.crop for rule in load_rules()]
    rows = [
        [location, *(coloured(summary[location, crop]) for crop in crops)] for location in LOCATIONS
    ]
    return markdown_table(["Location", *crops], rows)


def dryness_table(water: pd.DataFrame) -> str:
    rows = [
        [w.location, w.dryness_now_mm, f"{w.dryness_2046_low_mm} to {w.dryness_2046_high_mm}"]
        for w in water.itertuples()
    ]
    return markdown_table(["Location", "Now (mm)", "Around 2046 (mm)"], rows)


def irrigation_table(water: pd.DataFrame) -> str:
    """Irrigation need, with a "+" where the place is drier than the published table."""
    crops = {
        "maincrop_potatoes": ("Maincrop potatoes now", "Maincrop 2046"),
        "field_vegetables": ("Field vegetables now", "Vegetables 2046"),
        "sugar_beet": ("Sugar beet now", "Sugar beet 2046"),
    }

    def shown(row: pd.Series, crop: str, when: str) -> str:
        plus = "+" if row[f"beyond_published_table_{when}"] else ""
        return f"{row[f'{crop}_{when}_mm']}{plus}"

    rows = []
    for _, row in water.iterrows():
        cells = [row.location]
        for crop in crops:
            low, high = shown(row, crop, "2046_low"), shown(row, crop, "2046_high")
            cells += [shown(row, crop, "now"), low if low == high else f"{low} to {high}"]
        rows.append(cells)
    return markdown_table(["Location", *(h for pair in crops.values() for h in pair)], rows)


def rules_table() -> str:
    """The crop rules with their sources, evidence and review status."""
    rows = []
    for rule in load_rules():
        sources = " and ".join(f"[{s['name']}]({s['url']})" for s in rule.about.sources)
        rows.append(
            [rule.crop, rule.about.in_words, sources, rule.about.evidence, rule.about.status]
        )
    headings = ["Crop", "Rule", "Source", "How good is the evidence?", "Review"]
    return markdown_table(headings, rows)


def rule_summary(rule: Rule) -> str:
    """One crop's rule and sources, for that crop's section of the Evidence page."""
    sources = " and ".join(f"[{s['name']}]({s['url']})" for s in rule.about.sources)
    return (
        f"- **Our rule:** {rule.about.in_words}.\n"
        f"- **Where it comes from:** {sources}\n"
        f"- **How good is the evidence?** {rule.about.evidence}.\n"
        f"- **Review:** {rule.about.status}\n"
    )


def soils_table() -> str:
    crops = [rule.crop for rule in load_rules() if rule.uses_soil]
    rows = [
        [soil.name, *(f"{soil.water_supplied(crop):.0f} mm" for crop in crops)]
        for soil in load_soils().values()
    ]
    return markdown_table(["Soil", *crops], rows)


def heat_correction_table() -> str:
    """The heat units a day added back in each month."""
    names = MONTHS.split()
    rows = [[names[m], f"{c:.2f}"] for m, c in enumerate(monthly_average_correction()) if c]
    return markdown_table(["Month", "Added (heat units a day)"], rows)


def _find_rule(crop: str) -> Rule:
    return next(rule for rule in load_rules() if rule.crop == crop)


def warmth_example() -> str:
    """One warmth rule at one place: years that reach each cut-off, then the rating."""
    rule = _find_rule(EXAMPLE_WARMTH_CROP)
    assert isinstance(rule, WarmthRule)
    any_soil = load_soils()[SOIL_SHOWN]
    first, last = RECORDED_YEARS
    cases = [(f"Recorded, {first} to {last}", recorded(EXAMPLE_LOCATION))]
    for future in FUTURES:
        weather = future_weather(EXAMPLE_LOCATION, future, EXAMPLE_PERIOD)
        cases.append((f"{future.emissions.capitalize()} emissions, version {future.run}", weather))

    rows = []
    for name, weather in cases:
        warmth = rule.warmth(weather)
        years = len(warmth)
        rows.append(
            [
                name,
                f"{warmth.mean():,.0f}",
                f"{(warmth >= rule.suits.at_least).sum()} of {years}",
                f"{(warmth >= rule.possible.at_least).sum()} of {years}",
                coloured(rule.rate(weather, any_soil)),
            ]
        )
    headings = [
        "Weather",
        "Average heat units",
        f"Years reaching {rule.suits.at_least:,}",
        f"Years reaching {rule.possible.at_least:,}",
        "Rating",
    ]
    return markdown_table(headings, rows)


def water_example() -> str:
    """One water rule at one place on recorded weather, step by step, on both soils."""
    rule = _find_rule(EXAMPLE_WATER_CROP)
    assert isinstance(rule, WaterRule)
    weather = recorded(EXAMPLE_LOCATION)
    soils: list[Soil] = list(load_soils().values())
    rain = weather.rain[:, APRIL_TO_SEPTEMBER].sum(axis=1).mean()
    warmth = day_degrees_above_zero(weather, APRIL_TO_SEPTEMBER).mean()

    def for_each_soil(value) -> list[str]:
        return [value(soil) for soil in soils]

    def balance(soil: Soil) -> str:
        shortfall = rule.shortfall(weather, soil)
        return f"{abs(shortfall):.0f} mm {'short' if shortfall > 0 else 'to spare'}"

    rows = [
        ["April to September rain", *[f"{rain:.0f} mm"] * len(soils)],
        ["April to September warmth", *[f"{warmth:,.0f} day degrees"] * len(soils)],
        ["Water the crop needs", *[f"{rule.water_needed(weather):.0f} mm"] * len(soils)],
        ["Water the soil gives", *for_each_soil(lambda s: f"{s.water_supplied(rule.crop):.0f} mm")],
        ["Difference", *for_each_soil(balance)],
        ["Rating", *for_each_soil(lambda s: coloured(rule.rate(weather, s)))],
    ]
    return markdown_table(["Step", *(soil.name for soil in soils)], rows)


def dryness_example() -> str:
    """The running balance of evaporation and rain through the latest recorded year."""
    weather = recorded(EXAMPLE_LOCATION)
    latitude, _ = LOCATIONS[EXAMPLE_LOCATION]
    scaling = evaporation_scaling(EXAMPLE_LOCATION)
    evaporation = (hargreaves_evaporation(weather, latitude) * scaling)[-1]
    rain = weather.rain[-1]
    shortage = 0.0
    rows = []
    for month, name in enumerate(MONTHS.split()):
        shortage = max(shortage + evaporation[month] - rain[month], 0)
        rows.append([name, f"{evaporation[month]:.0f}", f"{rain[month]:.0f}", f"{shortage:.0f}"])
    return markdown_table(["Month", "Evaporation (mm)", "Rain (mm)", "Running shortage (mm)"], rows)


def write_tables(ratings: pd.DataFrame, water: pd.DataFrame, folder: Path = TABLES_FOLDER) -> None:
    """Write every table the pages include."""
    tables = {file: ratings_table(ratings, period) for period, file in RATING_TABLES.items()}
    tables |= {
        "dryness": dryness_table(water),
        "need": irrigation_table(water),
        "method-rules": rules_table(),
        "method-soils": soils_table(),
        "method-heat-correction": heat_correction_table(),
        "method-example-warmth": warmth_example(),
        "method-example-water": water_example(),
        "method-example-dryness": dryness_example(),
    }
    tables |= {
        f"evidence-{rule.crop.lower().replace(' ', '-')}": rule_summary(rule)
        for rule in load_rules()
    }
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in tables.items():
        (folder / f"{name}.md").write_text(text)
