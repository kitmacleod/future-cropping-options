"""Write the tables that the web pages include, as Markdown in `_tables/`.

Every number in a results table, and every number in the worked examples on the
Methodology page, is written here from the results. None is typed by hand.
"""

from collections.abc import Iterable, Sequence
from pathlib import Path

import pandas as pd

from cropping_options.results import NOW, agreement, weather_cases
from cropping_options.rules import (
    CropRule,
    DrySummerCheck,
    Field,
    Soil,
    WarmthCheck,
    load_irrigation_choices,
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
from cropping_options.wet_ground import load_wet_ground_table

MONTHS = "January February March April May June July August September October November December"

RATING_TABLES = {NOW: "now", "next 10 years": "next10", "around 2046": "2046"}
RATING_STYLES = {
    "Suits": "r-suits",
    "Possible": "r-possible",
    "Unsuitable": "r-unsuitable",
    "Too close": "r-close",
}

# The main results tables on the web pages use this soil, without irrigation.
SOIL_SHOWN = "medium"

# The tables of soils and irrigation show these crops.
CROPS_COMPARED = ("Winter wheat", "Potatoes")

# The worked examples on the Methodology page.
EXAMPLE_LOCATION = "Norfolk"
EXAMPLE_WARMTH_CROP = "Soya"
EXAMPLE_PERIOD = "next 10 years"
EXAMPLE_WATER_CROP = "Winter wheat"
WET_EXAMPLE_LOCATION = "Ayrshire"


def markdown_table(headings: Sequence[str], rows: Iterable[Sequence[object]]) -> str:
    """A Markdown table as text."""
    lines = [headings, ["---"] * len(headings), *rows]
    return "".join("| " + " | ".join(str(cell) for cell in line) + " |\n" for line in lines)


def coloured(rating: str) -> str:
    """A rating wrapped in the style that colours it on the page."""
    style = next(style for start, style in RATING_STYLES.items() if rating.startswith(start))
    return f"[{rating}]{{.{style}}}"


def ratings_table(ratings: pd.DataFrame, period: str) -> str:
    """Location by crop, for one period, on the soil the pages show, without irrigation."""
    shown = ratings[
        (ratings.period == period)
        & (ratings.soil == load_soils()[SOIL_SHOWN].name)
        & (ratings.irrigation == "none")
    ]
    summary = shown.groupby(["location", "crop"]).rating.apply(agreement)
    crops = [rule.crop for rule in load_rules()]
    rows = [
        [location, *(coloured(summary[location, crop]) for crop in crops)] for location in LOCATIONS
    ]
    return markdown_table(["Location", *crops], rows)


def comparison_table(ratings: pd.DataFrame, by: str, keep: str, value: str) -> str:
    """Today's ratings side by side, by soil or by irrigation choice, for wheat and potatoes.

    `by` is the column to compare. `keep` and `value` hold the other one still.
    """
    shown = ratings[(ratings.period == NOW) & (ratings[keep] == value)]
    rating = shown.set_index(["location", "crop", by]).rating
    columns = [(crop, option) for crop in CROPS_COMPARED for option in ratings[by].unique()]
    headings = [f"{crop}: {option.lower()}" for crop, option in columns]
    rows = [
        [location, *(coloured(rating[location, crop, option]) for crop, option in columns)]
        for location in LOCATIONS
    ]
    return markdown_table(["Location", *headings], rows)


def wet_days_table() -> str:
    """Days a year when the soil is full of water, now and around 2046."""
    rows = []
    for location in LOCATIONS:
        cases = weather_cases(location)
        later = [round(case.wet_days) for case in cases if case.period == "around 2046"]
        rows.append([location, round(cases[0].wet_days), f"{min(later)} to {max(later)}"])
    return markdown_table(["Location", "Now (days a year)", "Around 2046 (days a year)"], rows)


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


def rule_summary(rule: CropRule) -> str:
    """One crop's rule and sources, for that crop's section of the Evidence page."""
    sources = " and ".join(f"[{s['name']}]({s['url']})" for s in rule.about.sources)
    return (
        f"- **Our rule:** {rule.about.in_words}.\n"
        f"- **Where it comes from:** {sources}\n"
        f"- **How good is the evidence?** {rule.about.evidence}.\n"
        f"- **Review:** {rule.about.status}\n"
    )


def soils_table() -> str:
    """Water each soil gives crops that root like wheat, and like potatoes."""
    rows = [
        [soil.name, *(f"{soil.water_supplied(roots):.0f} mm" for roots in ("wheat", "potatoes"))]
        for soil in load_soils().values()
    ]
    return markdown_table(["Soil", "Roots like wheat", "Roots like potatoes"], rows)


def heat_correction_table() -> str:
    """The heat units a day added back in each month."""
    names = MONTHS.split()
    rows = [[names[m], f"{c:.2f}"] for m, c in enumerate(monthly_average_correction()) if c]
    return markdown_table(["Month", "Added (heat units a day)"], rows)


def _find_rule(crop: str) -> CropRule:
    return next(rule for rule in load_rules() if rule.crop == crop)


def warmth_example() -> str:
    """One warmth check at one place: years that reach each cut-off, then its rating."""
    rule = _find_rule(EXAMPLE_WARMTH_CROP)
    check = rule.find(WarmthCheck)
    soil, irrigation = load_soils()[SOIL_SHOWN], load_irrigation_choices()["none"]
    first, last = RECORDED_YEARS
    cases = [(f"Recorded, {first} to {last}", recorded(EXAMPLE_LOCATION))]
    for future in FUTURES:
        weather = future_weather(EXAMPLE_LOCATION, future, EXAMPLE_PERIOD)
        cases.append((f"{future.emissions.capitalize()} emissions, version {future.run}", weather))

    rows = []
    for name, weather in cases:
        warmth = check.warmth(weather)
        years = len(warmth)
        rows.append(
            [
                name,
                f"{warmth.mean():,.0f}",
                f"{(warmth >= check.suits.at_least).sum()} of {years}",
                f"{(warmth >= check.possible.at_least).sum()} of {years}",
                coloured(check.rate(Field(weather, 0, soil, irrigation))),
            ]
        )
    headings = [
        "Weather",
        "Average heat units",
        f"Years reaching {check.suits.at_least:,}",
        f"Years reaching {check.possible.at_least:,}",
        "Rating on warmth",
    ]
    return markdown_table(headings, rows)


def water_example() -> str:
    """One crop at one place on recorded weather, check by check, on every soil."""
    rule = _find_rule(EXAMPLE_WATER_CROP)
    check = rule.find(DrySummerCheck)
    now = weather_cases(EXAMPLE_LOCATION)[0]
    weather = now.weather
    irrigation = load_irrigation_choices()["none"]
    soils: list[Soil] = list(load_soils().values())
    rain = weather.rain[:, APRIL_TO_SEPTEMBER].sum(axis=1).mean()
    warmth = day_degrees_above_zero(weather, APRIL_TO_SEPTEMBER).mean()

    def for_each_soil(value) -> list[str]:
        return [value(Field(weather, now.wet_days, soil, irrigation)) for soil in soils]

    def balance(field: Field) -> str:
        shortfall = check.shortfall(field)
        return f"{abs(shortfall):.0f} mm {'short' if shortfall > 0 else 'to spare'}"

    def supplied(field: Field) -> str:
        return f"{field.soil.water_supplied(check.sum):.0f} mm"

    rows = [
        ["April to September rain", *[f"{rain:.0f} mm"] * len(soils)],
        ["April to September warmth", *[f"{warmth:,.0f} day degrees"] * len(soils)],
        ["Water the crop needs", *[f"{check.water_needed(weather):.0f} mm"] * len(soils)],
        ["Water the soil gives", *for_each_soil(supplied)],
        ["Difference", *for_each_soil(balance)],
        ["Rating on summer water", *for_each_soil(lambda f: coloured(check.rate(f)))],
    ]
    return markdown_table(["Step", *(soil.name for soil in soils)], rows)


def wet_ground_example() -> str:
    """The wet ground check at one place, step by step, on every soil."""
    wet_days = weather_cases(WET_EXAMPLE_LOCATION)[0].wet_days
    table = load_wet_ground_table()
    rows = []
    for soil in load_soils().values():
        land = (soil.texture_group, soil.coarse_subsoil, wet_days)
        rows.append(
            [
                soil.name,
                round(wet_days),
                table.class_for(soil.coarse_subsoil, wet_days),
                table.grade_for(*land),
                coloured(table.rating(*land)),
            ]
        )
    headings = ["Soil", "Wet days a year", "Wetness class", "Land grade", "Rating on wet ground"]
    return markdown_table(headings, rows)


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
        "soils-compared": comparison_table(ratings, "soil", keep="irrigation", value="none"),
        "irrigation-compared": comparison_table(
            ratings, "irrigation", keep="soil", value=load_soils()["light"].name
        ),
        "wet-days": wet_days_table(),
        "dryness": dryness_table(water),
        "need": irrigation_table(water),
        "method-rules": rules_table(),
        "method-soils": soils_table(),
        "method-heat-correction": heat_correction_table(),
        "method-example-warmth": warmth_example(),
        "method-example-water": water_example(),
        "method-example-wet-ground": wet_ground_example(),
        "method-example-dryness": dryness_example(),
    }
    tables |= {
        f"evidence-{rule.crop.lower().replace(' ', '-')}": rule_summary(rule)
        for rule in load_rules()
    }
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in tables.items():
        (folder / f"{name}.md").write_text(text)
