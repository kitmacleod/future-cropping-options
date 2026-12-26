"""Rate every crop at every location, period and climate future."""

from collections.abc import Iterator

import pandas as pd

from cropping_options.rules import RATINGS, load_rules, load_soils
from cropping_options.settings import FUTURE_PERIODS, FUTURES, LOCATIONS, Future
from cropping_options.water import average_dryness, load_irrigation_table
from cropping_options.weather import Weather, future_weather, recorded

NOW = "now"
PERIODS = (NOW, *FUTURE_PERIODS)

# With 8 futures, we give a rating only if at least this many agree.
FUTURES_THAT_MUST_AGREE = 6


def weather_cases(location: str) -> Iterator[tuple[str, Future | None, Weather]]:
    """Every period and future to rate: recorded weather once, then 8 futures each."""
    yield NOW, None, recorded(location)
    for period in FUTURE_PERIODS:
        for future in FUTURES:
            yield period, future, future_weather(location, future, period)


def rate_everything() -> pd.DataFrame:
    """One row per location, period, future, crop and (where it matters) soil."""
    rows = []
    for location in LOCATIONS:
        for period, future, weather in weather_cases(location):
            for rule in load_rules():
                for soil in load_soils().values():
                    rows.append(
                        {
                            "location": location,
                            "period": period,
                            "emissions": future.emissions if future else "recorded",
                            "run": future.run if future else "recorded",
                            "crop": rule.crop,
                            "soil": soil.name if rule.uses_soil else "any",
                            "rating": rule.rate(weather, soil),
                        }
                    )
    # Warmth rules give the same answer on every soil, so keep one copy.
    return pd.DataFrame(rows).drop_duplicates(ignore_index=True)


def agreement(ratings: pd.Series) -> str:
    """Sum up the ratings from several futures in a few words.

    "Suits, 7 of 8" if enough futures agree, otherwise "Too close to call"
    with the count for each rating.
    """
    if len(ratings) == 1:
        return ratings.iloc[0]
    counts = ratings.value_counts()
    if counts.iloc[0] >= FUTURES_THAT_MUST_AGREE:
        return f"{counts.index[0]}, {counts.iloc[0]} of {len(ratings)}"
    split = ", ".join(f"{counts[r]} {r.lower()}" for r in RATINGS if r in counts)
    return f"Too close to call: {split}"


def dryness_and_irrigation() -> pd.DataFrame:
    """Summer dryness and irrigation need at each location, one row per location."""
    table = load_irrigation_table()
    rows = []
    for location in LOCATIONS:
        by_period: dict[str, list[float]] = {period: [] for period in PERIODS}
        for period, _, weather in weather_cases(location):
            by_period[period].append(average_dryness(location, weather))
        now = by_period[NOW][0]
        next_10, by_2046 = by_period["next 10 years"], by_period["around 2046"]
        row = {
            "location": location,
            "dryness_now_mm": round(now),
            "dryness_next10_low_mm": round(min(next_10)),
            "dryness_next10_high_mm": round(max(next_10)),
            "dryness_2046_low_mm": round(min(by_2046)),
            "dryness_2046_high_mm": round(max(by_2046)),
            "beyond_published_table_now": table.is_off_the_scale(now),
            "beyond_published_table_2046_low": table.is_off_the_scale(min(by_2046)),
            "beyond_published_table_2046_high": table.is_off_the_scale(max(by_2046)),
        }
        for crop in table.need_mm:
            column = crop.lower().replace(" ", "_")
            row[f"{column}_now_mm"] = table.need(crop, now)
            row[f"{column}_2046_low_mm"] = table.need(crop, min(by_2046))
            row[f"{column}_2046_high_mm"] = table.need(crop, max(by_2046))
        rows.append(row)
    return pd.DataFrame(rows)
