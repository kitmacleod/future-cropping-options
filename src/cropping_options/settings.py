"""Places, periods and folders used throughout the project.

Anything a reader might want to argue with about a *crop* (cut-offs, seasons,
soils) lives in the `rules/` folder instead, in plain text files.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

PROJECT_FOLDER = Path(__file__).resolve().parents[2]
RULES_FOLDER = PROJECT_FOLDER / "rules"
DATA_FOLDER = PROJECT_FOLDER / "data"
WEATHER_FOLDER = DATA_FOLDER / "weather"
TABLES_FOLDER = PROJECT_FOLDER / "_tables"
DOWNLOAD_CACHE = PROJECT_FOLDER / ".cache"

# The 12 sample points, as (latitude, longitude) in degrees.
# They are single points on a map, not real farms.
LOCATIONS: dict[str, tuple[float, float]] = {
    "Kent": (51.25, 0.55),
    "Norfolk": (52.70, 1.10),
    "Cambridgeshire": (52.35, 0.05),
    "Herefordshire": (52.10, -2.75),
    "Devon": (50.75, -3.40),
    "Vale of Glamorgan": (51.45, -3.45),
    "Pembrokeshire": (51.80, -4.95),
    "Cheshire": (53.10, -2.60),
    "Vale of York": (53.95, -1.20),
    "Ayrshire": (55.50, -4.50),
    "East Lothian": (55.97, -2.80),
    "Aberdeenshire": (57.35, -2.35),
}


@dataclass(frozen=True)
class Future:
    """One climate future: an emissions pathway and one version of the climate model."""

    emissions: str  # "low" (RCP2.6) or "high" (RCP8.5)
    run: str  # CHESS-SCAPE ensemble member: "01", "04", "06" or "15"


# CHESS-SCAPE's names for the two emissions pathways.
EMISSIONS_CODES = {"low": "rcp26", "high": "rcp85"}
MODEL_RUNS = ("01", "04", "06", "15")
FUTURES = [Future(emissions, run) for emissions in EMISSIONS_CODES for run in MODEL_RUNS]

# The one future with the extra data (daily temperature, sun, humidity and wind)
# that we use to calibrate heat units and evaporation.
CALIBRATION_FUTURE = Future("high", "01")

# First and last year of each period, both included.
RECORDED_YEARS = (2006, 2025)
FUTURE_PERIODS = {"next 10 years": (2027, 2046), "around 2046": (2037, 2056)}

# February is 28.25 days, to allow for leap years.
DAYS_IN_MONTH = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])

# Months are stored in columns 0 to 11, so April to September is columns 3 to 8.
JANUARY_TO_JUNE = slice(0, 6)
APRIL_TO_SEPTEMBER = slice(3, 9)
