# Changelog

What has changed in the site, the crop rules and the code. The layout follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the numbers follow [Semantic Versioning](https://semver.org/).

**What the numbers mean here**

- **0.x** means early work that is not yet checked. Anything may change.
- **The middle number** goes up when a rating could change or something new is added: a crop, a rule, a county or a feature.
- **The last number** goes up for corrections and wording that leave the ratings alone.
- **1.0.0** will be the first version whose crop rules have been checked by land managers.

## 0.1.0 - 2026-12-27

The first numbered version.

### Crop rules

- Six crops: winter wheat, potatoes, forage maize, soya, sunflower and wine grapes. None of the rules has been reviewed yet.
- The sunflower rule uses 1,400 day degrees above 6 °C from mid-April to the end of September. A trial rule of 1,500 from May was replaced on 26 December 2026, before this version, because two farming sources published in 2026 agree on the new figure.

### Site

- Choose a county, soil and current crop on the first page to see the answer straight away, with the reasons behind it.
- Results for 12 counties now, over the next 10 years and around 2046.
- Water page with summer dryness and irrigation need.
- Evidence page with the sources and farm reports for each crop. It replaces the "Farming press" page.
- Methodology page with every step, formulas and worked examples.
- Every page now leads on to the next.
- Dark mode, and a visitor count without cookies.

### Code and data

- Documented Python package, with the crop rules in plain text files.
- Weather for the 12 points included, so the results can be rebuilt in seconds.
- Automatic tests.
- MIT licence for the code and text. The weather data stays under the Open Government Licence.
