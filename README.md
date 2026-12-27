# Future cropping options (v0.2)

Which crops could suit a place in the UK now, over the next 10 years, and around 2046?

This is early work. It is not advice, and it has not been checked by land managers yet.

- **Choose a county, soil and irrigation:** https://kitmacleod.github.io/future-cropping-options/
- **How it works, step by step:** [Methodology](https://kitmacleod.github.io/future-cropping-options/methodology.html)
- **What has changed:** [Changelog](CHANGELOG.md)
- **Comments and corrections:** please open a GitHub issue

## Where things are

| Folder | What it holds |
| --- | --- |
| `rules/` | The crop rules, soils, wet ground tables and irrigation figures, with their sources. **Start here if you know about crops** |
| `src/cropping_options/` | The code that applies the rules |
| `data/` | Results and weather ([what each column means](data/README.md)) |
| `checks/` | Scripts behind the checks quoted on the site |
| `tests/` | Automated tests |
| `_content/`, `_tables/`, `*.qmd` | Text and tables for the website |

## How the code fits together

```text
data/weather/*.csv.gz        rules/*.toml
        |                         |
   weather.py                     |
   recorded weather, and          |
   the same shifted to            |
   each future                    |
        |                         |
        +--> warmth.py  --> rules.py    one rating
        |                         |
        +--> wet_ground.py ------>+     days when the soil is full of water
        |                         |
        +--> water.py             |     dryness and irrigation need
                 |                |
                 +--> results.py <+     every place, period and future
                          |
                      pages.py          tables for the website
                      your_land.py      answers for the first page
```

`your-land.js` shows the answers on the first page. It does no sums. `settings.py` holds the locations and time periods. `download.py` fetches the weather from its source.

## Run it

You need Python 3.11 or later.

```sh
python -m venv .venv
source .venv/bin/activate        # on Windows: .venv\Scripts\activate
pip install -e ".[dev]"

python -m cropping_options       # writes data/*.csv and _tables/*.md, in a few seconds
pytest                           # runs the tests
```

The tests do three jobs:

- **Check the sums.** `test_worked_by_hand.py` works out sample results a second way. `test_water.py` compares the evaporation formulas with published answers.
- **Check the logic**, such as what happens exactly on a cut-off. These are the files named after each part of the code.
- **Notice changes.** `test_published_results.py` fails if the published files no longer match the code and rules.

To repeat the checks quoted on the site:

```sh
python checks/method_checks.py

pip install -e ".[checks]"
python checks/field_outlines.py  # downloads about 250 MB
```

### Fetch the weather again

You do not need to do this, because the weather for the 12 points is in `data/weather/`. If you add a location in `settings.py`, you do:

```sh
pip install -e ".[download]"
python -m cropping_options download   # downloads about 25 GB, keeps about 1 MB
```

The files come from the [CEDA archive](https://catalogue.ceda.ac.uk/), which may ask for a free account. If so, create an access token there and set it as `CEDA_TOKEN`. Each large file is deleted once the points have been read from it.

## Change or add a rule

1. Edit `rules/crop-rules.toml`. The notes at the top explain each field.
2. Give the source, and set the status to `Not yet reviewed`.
3. Run `python -m cropping_options`, then look at what changed with `git diff _tables`.
4. Run `pytest`, then commit the lot together.

## Change the words

Edit the text and push to `main`, or edit it on GitHub and commit. The site rebuilds and publishes itself in a few minutes.

- **Page titles and subtitles** are in the `.qmd` files.
- **Everything else on a page** is in the file of the same name in `_content/`.

Every push to `main` runs the tests and then publishes. If a test fails, the live site stays as it was. The [Actions page](https://github.com/kitmacleod/future-cropping-options/actions) shows how each one went.

## Preview the website

Install [Quarto](https://quarto.org), then run `quarto preview`. The page in your browser updates each time you save a file. To build the site once, into `_site/`, run `quarto render`.

## Release a new version

Versions follow [Semantic Versioning](https://semver.org/). The [changelog](CHANGELOG.md) says what each number means here.

1. Add the changes to the top of `CHANGELOG.md`.
2. Set the same number in `pyproject.toml`, and its first two parts in the banner in `_quarto.yml`, the title of this file and `_content/limitations.md`. A test checks that they agree.
3. Commit, push to `main`, and tag the commit, such as `git tag v0.2.0`.

## Licence

The code, rules files and text are under the [MIT licence](LICENSE). You can use, change and share them if you keep the licence notice.

**The MIT licence does not cover other people's material:**

- **Weather data in `data/weather/`** stays under the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). It is an extract for 12 points, with units converted, from HadUK-Grid (Met Office) and CHESS-SCAPE (UK Centre for Ecology & Hydrology). Credit them if you reuse it.
- **Published figures quoted in `rules/`**, such as the Environment Agency irrigation table, belong to the sources named beside them.
