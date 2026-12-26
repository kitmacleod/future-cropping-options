Each crop has a written rule. We compare the rule with the weather and soil at a place, now and in the future. No artificial intelligence model decides the ratings.

## The rules

Every rule is a **draft**. Each will be reviewed first by the project lead, then by a specialist, and those two stages are always shown separately.

| Crop | Rule | Source | How good is the evidence? |
| --- | --- | --- | --- |
| Winter wheat | Suits if the soil ends an average summer no more than 20 mm short of what the crop needs. Possible down to 50 mm short | [Land classification guidelines, 1988](https://www.gov.wales/sites/default/files/publications/2026-09/atisn27336doc3_0.pdf) | Official, but written to grade land, not to choose crops. May be too harsh on light land |
| Potatoes | Suits without irrigation if no more than 30 mm short. Possible with irrigation if drier. Unsuitable if January to June is too cold (under 1,125 day degrees above 0 °C) | [Same guidelines](https://www.gov.wales/sites/default/files/publications/2026-09/atisn27336doc3_0.pdf) and a [Cranfield study](https://core.ac.uk/download/19542617.pdf) | Good: two UK sources |
| Forage maize | Suits if mid-April to mid-October gives 2,750 maize heat units in 8 years out of 10. Possible at 2,500 | [Farmers Weekly](https://www.fwi.co.uk/livestock/how-maize-ontario-heat-units-can-help-variety-selection) and [LG Seeds](https://lgseeds.co.uk/heat-unit-map-aids-maize-variety-selection/) | Fair: trade guidance, not trials. Assumes no film |
| Soya | Suits if 16 May to 30 September gives 2,600 heat units in 8 years out of 10. Possible at 2,300 | [Legume Hub](https://legumehub.eu/is_article/growing-soybean-in-north-western-europe/) | Fair: based on the authors' experience |
| Sunflower | Suits if mid-April to the end of September gives 1,400 day degrees above 6 °C in 8 years out of 10. Possible in 5 to 7 | [United Oilseeds, 2026](https://www.unitedoilseeds.co.uk/images/uploads/documents/United_Oilseeds_Sunflower_Growing_Guide_2026.pdf) and [South East Farmer, 2026](https://www.southeastfarmer.net/arable/why-not-try-growing-sunflowers-this-spring) | Fair: trade guidance that growers use. Covers warmth only |
| Wine grapes | Suits if April to October averages 14 °C in 8 years out of 10. Possible at 13 °C | [UK viticulture study](https://eprints.lse.ac.uk/115706/1/ppp_57.pdf) | Good for warmth. Spring frost is not tested |

The "8 years out of 10" and "5 years out of 10" cut-offs are our own choice. So are the soya season dates.

## The weather

- **Now** is recorded monthly weather for 2006 to 2025 from HadUK-Grid, on a 1 km grid.
- **The future** comes from CHESS-SCAPE, also on a 1 km grid. We use 8 futures: 4 versions of the climate model, each with lower (RCP2.6) and high (RCP8.5) emissions.
- **The next 10 years** averages 2027 to 2046. **Around 2046** averages 2037 to 2056. A 20-year average is needed because single years cannot be forecast.
- For each month we take the change between the model's own 2006 to 2025 and the later period. We add the temperature change to each recorded year, and multiply the rainfall by its change.

## The soil

The results use two example soils, not mapped ones: a deep clay loam and a deep loamy sand, both without stones. The water they can supply to the crop is worked out from the 1988 guidelines.

| Soil | Wheat | Potatoes |
| --- | --- | --- |
| Clay loam | 155 mm | 117 mm |
| Loamy sand | 97 mm | 73 mm |

The crop's need, in mm, comes from the same guidelines. *Rain* is April to September rainfall in mm. *Warmth* is April to September day degrees above 0 °C.

- Wheat: 325.4 − 162.3 × log₁₀(rain) + 0.08022 × warmth
- Potatoes: 326.4 − 196.5 × log₁₀(rain) + 0.1127 × warmth

## Summer dryness and irrigation

1. Estimate monthly evaporation from temperature (the Hargreaves method).
2. Scale it to the fuller Penman-Monteith method, which also uses sun, wind and humidity. The scaling is 0.88 to 1.02 depending on the place, and comes from one of the 8 futures.
3. Keep a running balance of evaporation less rain through each year. Take the driest point, and average it over the 20 years.
4. Look up the irrigation need for that dryness in Table 1.8 of [Environment Agency report W157](https://assets.publishing.service.gov.uk/media/5a7c8056ed915d6969f45519/str-w157-e-e.pdf), for a medium soil.

## Checks we made

- **Heat units.** Working from monthly averages came within 7% of daily figures over April to October, in every place and year tested.
- **Soya.** The pattern agrees with a separate Rothamsted study.
- **Dryness.** For 1981 to 2000 the method gives 164 to 209 mm at our Norfolk point. The report puts a farm near Thetford at about 200 mm for its period. This used the climate model's weather, not recorded weather, so it does not check the "now" figures.
- **Recorded against modelled dryness.** For 2006 to 2025, recorded weather gives 291 mm at the Norfolk point and the 8 model runs give 192 to 267 mm. In Cambridgeshire and Norfolk the recorded figure is above every run. Elsewhere in England it falls within or just below their range.
- **5 years against 10.** The projected difference was about 0.1 °C, too small to show separately.

## Code and data

The code and the full table of ratings are kept with these pages, in the `code` and `data` folders. Weather data: HadUK-Grid (Met Office) and CHESS-SCAPE (UK Centre for Ecology & Hydrology), both free to download under the Open Government Licence.
