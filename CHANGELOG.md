# Changelog

What has changed in the site, the crop rules and the code. The layout follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the numbers follow [Semantic Versioning](https://semver.org/).

**What the numbers mean here**

- **0.x** means early work that is not yet checked. Anything may change.
- **The middle number** goes up when a rating could change or something new is added: a crop, a rule, a county or a feature.
- **The last number** goes up for corrections and wording that leave the ratings alone.
- **1.0.0** will be the first version whose crop rules have been checked by land managers.

## 0.2.1 - 2026-12-27

- New title and subtitle on the first page, and a link to the code in the footer.
- The site now rebuilds and publishes itself whenever a change reaches `main`.

## 0.2.0 - 2026-12-27

Soil and irrigation now change the ratings.

### Crop rules

- **Wet ground is tested for every crop**, using the 1988 land classification guidelines. It lowers most ratings on clay, above all in the wet west.
- **Soil type is tested** for potatoes and maize on clay, and soya on loamy sand. These are "possible" at best.
- **Summer water is tested for maize and soya** as well as wheat and potatoes.
- **Potatoes without irrigation** are now "unsuitable" when more than 55 mm short of water. Before, any shortage was "possible" because it could be irrigated.
- Warmth cut-offs have not changed.

### Site

- Choose irrigation on the first page: none, some or plenty. This replaces the choice of current crop.
- A third soil, clay. "Heavier" is now "medium".
- Each rating says what holds the crop back.
- Results page compares soils, and irrigation choices, side by side.
- Limits page says which effects of soil are still missing.

### Data

- `ratings.csv` has a new `irrigation` column, and a row for every soil and irrigation choice.

## 0.1.0 - 2026-12-27

The first numbered version. The ratings are the same as in the draft of the day before.

### Site

- Choose a county, soil and current crop on the first page to see the answer straight away, with the reasons behind it.
- "What we found" is now "Results".
- "Farming press" is now "Evidence", and is part of the methodology. It shows the sources and farm reports crop by crop.
- Every page leads on to the next.
- Version numbers and this changelog replace the "draft" label. The banner says the work is not yet checked by land managers.
- The methodology says who produced it.

## Before version numbers - 2026-12-26

The first day's work, published as a draft.

### Crop rules

- First rules for six crops: winter wheat, potatoes, forage maize, soya, sunflower and wine grapes. None had been reviewed.
- The sunflower rule changed the same day, from 1,500 day degrees from May to 1,400 day degrees above 6 °C from mid-April to the end of September. Two farming sources published in 2026 agree on the new figure.
- An irrigated crop on light loam is no longer used as evidence against the wheat rule, because the rule is for unirrigated loamy sand.

### Site

- First pages: overview, results, water, farming press, methodology, and limitations and risks.
- Results for 12 counties now, over the next 10 years and around 2046.
- Summer dryness, irrigation need, and how secure each source of water is.
- Site made public, with navigation down the left-hand side.
- Dark mode, and a visitor count without cookies.
- Footer simplified. The weather data credit moved to the methodology.
- Methodology rewritten to explain every step on the page, with formulas and worked examples, rather than pointing to the code.

### Code and data

- Code rewritten as a documented Python package, with the crop rules in plain text files. Every rating and water figure stayed the same.
- A step missing from one of the first scripts was restored, so the published tables could be rebuilt from the code.
- Weather for the 12 points included, so the results can be rebuilt in seconds.
- Automatic tests, then stronger ones after planting errors in the code to see which were caught. Some now work out results a second way.
- Evaporation compared with published figures for RAF Marham in Norfolk.
- Two sources of field outlines tested against official land parcels in England, for a future version.
- MIT licence for the code and text. The weather data stays under the Open Government Licence.
