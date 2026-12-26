"""Download the source weather data and keep only the 12 sample points.

You do not need this step to reproduce the results: the extracted weather is
already in `data/weather/`. Run it to check that extract against the source, or
after adding a location to `settings.py`.

Each source file covers the whole UK (up to about 900 MB). We download it,
read the 1 km square nearest to each location, save those few numbers in
`.cache/`, and delete the large file.

Sources, both from the CEDA archive under the Open Government Licence:

- HadUK-Grid v1.3.2 (Met Office): recorded monthly weather.
- CHESS-SCAPE (UK Centre for Ecology & Hydrology): projected weather.

CEDA may ask for a free account. If so, create an access token on its website
and put it in an environment variable called `CEDA_TOKEN`.
"""

import os
import shutil
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
from pyproj import Transformer

from cropping_options.settings import (
    CALIBRATION_FUTURE,
    DAYS_IN_MONTH,
    DOWNLOAD_CACHE,
    EMISSIONS_CODES,
    FUTURE_PERIODS,
    FUTURES,
    LOCATIONS,
    RECORDED_YEARS,
    WEATHER_FOLDER,
    Future,
)

HADUK_GRID = (
    "https://dap.ceda.ac.uk/badc/ukmo-hadobs/data/insitu/MOHC/HadOBS/HadUK-Grid/v1.3.2.ceda/1km"
)
HADUK_GRID_VERSION = "v20260512"
CHESS_SCAPE = "https://dap.ceda.ac.uk/badc/deposited2021/chess-scape/data"

RECORDED_VARIABLES = ("tasmax", "tasmin", "rainfall")
PROJECTED_VARIABLES = ("tasmax", "tasmin", "pr")
EVAPORATION_VARIABLES = ("rsds", "hurs", "sfcWind")

DAILY_SAMPLE_YEARS = (2010, 2011, 2012)
DAILY_SAMPLE_MONTHS = range(4, 11)  # April to October

# CHESS-SCAPE monthly files start in December 1980. We keep whole years from
# 1981 to the end of the last period we report, and nothing after it.
FIRST_PROJECTED_MONTH = "1980-12"
FIRST_YEAR_KEPT = 1981
LAST_YEAR_KEPT = max(last for _, last in FUTURE_PERIODS.values())

SECONDS_IN_DAY = 86_400
ZERO_CELSIUS_IN_KELVIN = 273.15
SIMULTANEOUS_DOWNLOADS = 4
DOWNLOAD_ATTEMPTS = 3

# Our name and unit for each source variable. Units are converted in `_convert`.
OUR_NAMES = {
    "tasmax": "tmax_c",
    "tasmin": "tmin_c",
    "rainfall": "rain_mm",
    "pr": "rain_mm",
    "rsds": "sunshine_w_m2",
    "hurs": "humidity_percent",
    "sfcWind": "wind_10m_m_s",
}


@dataclass(frozen=True)
class SourceFile:
    """One file in the CEDA archive and the variable we want from it."""

    url: str
    variable: str

    @property
    def cached_points(self) -> Path:
        return DOWNLOAD_CACHE / Path(self.url).with_suffix(".csv").name


def recorded_file(variable: str, year: int) -> SourceFile:
    """HadUK-Grid monthly values for one year."""
    name = f"{variable}_hadukgrid_uk_1km_mon_{year}01-{year}12.nc"
    return SourceFile(f"{HADUK_GRID}/{variable}/mon/{HADUK_GRID_VERSION}/{name}", variable)


def projected_file(future: Future, variable: str) -> SourceFile:
    """CHESS-SCAPE monthly values, December 1980 to November 2080."""
    code = f"{EMISSIONS_CODES[future.emissions]}_bias-corrected"
    name = f"chess-scape_{code}_{future.run}_{variable}_uk_1km_monthly_19801201-20801130.nc"
    return SourceFile(f"{CHESS_SCAPE}/{code}/{future.run}/monthly/{name}", variable)


def daily_file(variable: str, year: int, month: int) -> SourceFile:
    """CHESS-SCAPE daily values for one month (every model month has 30 days)."""
    code = f"{EMISSIONS_CODES[CALIBRATION_FUTURE.emissions]}_bias-corrected"
    run = CALIBRATION_FUTURE.run
    dates = f"{year}{month:02d}01-{year}{month:02d}30"
    name = f"chess-scape_{code}_{run}_{variable}_uk_1km_daily_{dates}.nc"
    return SourceFile(f"{CHESS_SCAPE}/{code}/{run}/daily/{variable}/{name}", variable)


def fetch_points(source: SourceFile) -> pd.DataFrame:
    """Return the source file's values at our locations: one row per time step."""
    if source.cached_points.exists():
        return pd.read_csv(source.cached_points)
    DOWNLOAD_CACHE.mkdir(exist_ok=True)
    large_file = source.cached_points.with_suffix(".nc")
    try:
        _download(source.url, large_file)
        points = _read_nearest_squares(large_file, source.variable)
    finally:
        large_file.unlink(missing_ok=True)
    points.to_csv(source.cached_points, index=False)
    return points


def _download(url: str, destination: Path) -> None:
    request = urllib.request.Request(url)
    if token := os.environ.get("CEDA_TOKEN"):
        request.add_header("Authorization", f"Bearer {token}")
    for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
        try:
            with (
                urllib.request.urlopen(request, timeout=120) as response,
                destination.open("wb") as file,
            ):
                if "/login" in response.geturl():
                    raise RuntimeError(f"CEDA wants a login for {url}. Set CEDA_TOKEN (see above).")
                shutil.copyfileobj(response, file, length=1 << 20)
            return
        except OSError:
            if attempt == DOWNLOAD_ATTEMPTS:
                raise
            time.sleep(2 * attempt)


def _read_nearest_squares(path: Path, variable: str) -> pd.DataFrame:
    """Read the 1 km grid square whose centre is nearest to each location."""
    to_national_grid = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)
    with h5py.File(path) as file:
        # The two datasets name their grid coordinates differently.
        is_chess_scape = "x" in file
        eastings = file["x" if is_chess_scape else "projection_x_coordinate"][:]
        northings = file["y" if is_chess_scape else "projection_y_coordinate"][:]
        columns = {}
        for location, (latitude, longitude) in LOCATIONS.items():
            easting, northing = to_national_grid.transform(longitude, latitude)
            row = np.abs(northings - northing).argmin()
            column = np.abs(eastings - easting).argmin()
            values = file[variable][:, row, column].astype(float)
            if (np.abs(values) > 1e10).any() or (values == -99_999).any():
                raise ValueError(f"{location} falls on a square with no data in {path.name}")
            columns[location] = values
    return pd.DataFrame(columns)


def _convert(points: pd.DataFrame, variable: str, month: pd.Series | None = None) -> pd.DataFrame:
    """Convert CHESS-SCAPE units: kelvin to °C, and kg/m²/s of rain to mm a month."""
    if variable in ("tasmax", "tasmin"):
        return points - ZERO_CELSIUS_IN_KELVIN
    if variable == "pr":
        days = DAYS_IN_MONTH[month.to_numpy() - 1]
        return points.mul(SECONDS_IN_DAY * days, axis=0)
    return points


def recorded_weather() -> pd.DataFrame:
    """Recorded monthly weather (HadUK-Grid is already in °C and mm)."""
    tables = []
    for variable in RECORDED_VARIABLES:
        for year in range(RECORDED_YEARS[0], RECORDED_YEARS[1] + 1):
            points = fetch_points(recorded_file(variable, year))
            labels = {"variable": OUR_NAMES[variable], "year": year, "month": range(1, 13)}
            tables.append(_with_labels(points, labels))
    return pd.concat(tables)


def projected_weather(futures: list[Future], variables: tuple[str, ...]) -> pd.DataFrame:
    """Projected monthly weather for some futures, in our units."""
    tables = []
    for future in futures:
        for variable in variables:
            points = fetch_points(projected_file(future, variable))
            dates = pd.period_range(FIRST_PROJECTED_MONTH, periods=len(points), freq="M")
            year, month = pd.Series(dates.year), pd.Series(dates.month)
            labels = {
                "emissions": future.emissions,
                "run": future.run,
                "variable": OUR_NAMES[variable],
                "year": year,
                "month": month,
            }
            table = _with_labels(_convert(points, variable, month), labels)
            tables.append(table[year.between(FIRST_YEAR_KEPT, LAST_YEAR_KEPT)])
    return pd.concat(tables)


def daily_sample() -> pd.DataFrame:
    """Three growing seasons of daily temperatures, used to calibrate heat units."""
    tables = []
    for variable in ("tasmax", "tasmin"):
        for year in DAILY_SAMPLE_YEARS:
            for month in DAILY_SAMPLE_MONTHS:
                points = _convert(fetch_points(daily_file(variable, year, month)), variable)
                labels = {
                    "variable": OUR_NAMES[variable],
                    "year": year,
                    "month": month,
                    "day": range(1, len(points) + 1),
                }
                tables.append(_with_labels(points, labels))
    return pd.concat(tables)


def _with_labels(points: pd.DataFrame, labels: dict) -> pd.DataFrame:
    return pd.concat([pd.DataFrame(labels, index=points.index), points], axis=1)


def all_source_files() -> list[SourceFile]:
    """Every file the project uses."""
    years = range(RECORDED_YEARS[0], RECORDED_YEARS[1] + 1)
    return [
        *(recorded_file(v, year) for v in RECORDED_VARIABLES for year in years),
        *(projected_file(future, v) for future in FUTURES for v in PROJECTED_VARIABLES),
        *(projected_file(CALIBRATION_FUTURE, v) for v in EVAPORATION_VARIABLES),
        *(
            daily_file(v, year, month)
            for v in ("tasmax", "tasmin")
            for year in DAILY_SAMPLE_YEARS
            for month in DAILY_SAMPLE_MONTHS
        ),
    ]


def download_all(folder: Path = WEATHER_FOLDER) -> None:
    """Download everything and write the four weather files to `folder`."""
    with ThreadPoolExecutor(SIMULTANEOUS_DOWNLOADS) as pool:
        list(pool.map(fetch_points, all_source_files()))
    tables = {
        "recorded-monthly": recorded_weather(),
        "projected-monthly": projected_weather(FUTURES, PROJECTED_VARIABLES),
        "projected-sun-humidity-wind": projected_weather(
            [CALIBRATION_FUTURE], EVAPORATION_VARIABLES
        ),
        "projected-daily-sample": daily_sample(),
    }
    folder.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        # A fixed timestamp keeps the file identical when the data are identical.
        compression = {"method": "gzip", "mtime": 0}
        table.to_csv(
            folder / f"{name}.csv.gz", index=False, float_format="%.4f", compression=compression
        )
