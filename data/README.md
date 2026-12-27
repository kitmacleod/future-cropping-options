# Data

All files are plain CSV. Those ending in `.gz` are compressed, and pandas, R and most tools open them directly.

`ratings.csv` and `irrigation-need.csv` are written by `python -m cropping_options`. Do not edit them by hand.

## ratings.csv

One row for each location, period, climate future, crop, soil and irrigation choice.

| Column | Meaning |
| --- | --- |
| `location` | One of 12 sample points, listed in `src/cropping_options/settings.py` |
| `period` | `now` (2006 to 2025), `next 10 years` (2027 to 2046) or `around 2046` (2037 to 2056) |
| `emissions` | `recorded`, `low` (RCP2.6) or `high` (RCP8.5) |
| `run` | Version of the climate model: `01`, `04`, `06` or `15`, or `recorded` |
| `crop` | Crop name |
| `soil` | `Loamy sand`, `Clay loam` or `Clay` |
| `irrigation` | `none`, `some` (makes up 50 mm of a summer shortage) or `plenty` (makes up all of it) |
| `rating` | `Suits`, `Possible` or `Unsuitable` |

## irrigation-need.csv

One row for each location.

| Column | Meaning |
| --- | --- |
| `dryness_..._mm` | How far short of water grass is at the driest point of an average summer. `low` and `high` are the range across 8 futures |
| `<crop>_..._mm` | Irrigation need in the driest year in five, on a medium soil |
| `beyond_published_table_...` | `True` where the place is drier than the published table covers, so the need is probably higher than shown |

## weather/

One column for each location. Temperatures are in °C and rain is in mm a month.

| File | Contents | Source |
| --- | --- | --- |
| `recorded-monthly.csv.gz` | 2006 to 2025 | HadUK-Grid v1.3.2 |
| `projected-monthly.csv.gz` | 8 futures, 1981 to 2056 | CHESS-SCAPE, bias-corrected |
| `projected-daily-sample.csv.gz` | Daily highs and lows, April to October, 2010 to 2012, one future | CHESS-SCAPE |
| `projected-sun-humidity-wind.csv.gz` | Monthly sunshine (W/m²), humidity (%) and wind at 10 m (m/s), one future | CHESS-SCAPE |

Contains Met Office and UK Centre for Ecology & Hydrology data under the Open Government Licence v3.0. The MIT licence on the rest of the project does not cover the files in `weather/`.
