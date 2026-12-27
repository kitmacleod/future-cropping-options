Each crop has a written rule. We compare the rule with the weather and soil at a place, now and in the future. No artificial intelligence model decides the ratings.

This page sets out every step, the sums behind it, and the choices we made ourselves. Each step links to the part of the code that does it.

Produced by Kit Macleod, assisted by Claude Opus.

::: {.callout-tip appearance="simple"}
**Short of time?** Read "The method in brief" and "Choices we made ourselves". **Checking a rule?** Go to the [Evidence](evidence.qmd) page, which has the sources and farm reports for each crop.
:::

## The method in brief

1. Take 20 years of recorded weather at a place.
2. Shift it by the change that 8 climate futures expect.
3. Work out how warm the season is, and how short of water the crop would be.
4. Compare those figures with the crop's rule to get "suits", "possible" or "unsuitable".
5. Count how many of the 8 futures agree. If fewer than 6 do, say "too close to call".
6. Test the rules against [what farms report](evidence.qmd).

Summer dryness and irrigation need are worked out separately, for the [Water](water.qmd) page. They do not change the ratings.

## Step 1: The rules

No rule has been reviewed yet. Each will be reviewed first by the project lead, then by a specialist, and those two stages are always shown separately.

::: {.wide-table}
{{< include _tables/method-rules.md >}}
:::

This table is written straight from [the rules file](https://github.com/kitmacleod/future-cropping-options/blob/main/rules/crop-rules.toml) that the code reads, so the page and the results use the same cut-offs. The [Evidence](evidence.qmd) page sets out the case for each rule, crop by crop. The [changelog](changelog.qmd) lists changes to the rules.

## Step 2: The weather now

"Now" is recorded monthly weather for 2006 to 2025 from HadUK-Grid, on a 1 km grid. We use the grid square nearest to each point. For each month we take the average daily high, the average daily low and the total rain.

Code: [download.py](https://github.com/kitmacleod/future-cropping-options/blob/main/src/cropping_options/download.py)

## Step 3: The weather in future

The future comes from CHESS-SCAPE, also on a 1 km grid. We use 8 futures: 4 versions of the climate model (numbered 01, 04, 06 and 15), each with low (RCP2.6) and high (RCP8.5) emissions.

- **The next 10 years** averages 2027 to 2046.
- **Around 2046** averages 2037 to 2056.

A 20-year average is needed because single years cannot be forecast. The two periods overlap, so expect them to look alike.

We do not use the climate model's weather directly. For each month, we take the change it shows between 2006 to 2025 and the later period, and apply that change to every recorded year:

- Future temperature = recorded temperature + change in average temperature
- Future rain = recorded rain × (later average rain ÷ 2006 to 2025 average rain)

This keeps the real ups and downs between years. It also means new kinds of extreme year are not shown.

Code: [weather.py](https://github.com/kitmacleod/future-cropping-options/blob/main/src/cropping_options/weather.py)

## Step 4: Is it warm enough?

Maize, soya, sunflower and vines are judged on warmth. Each rule adds up, or averages, the warmth over its season for each of the 20 years. The crop suits if enough of those years reach the cut-off.

| Measure | Used for | How it is worked out |
| --- | --- | --- |
| Maize heat units | Forage maize, soya | See the formula below |
| Day degrees above 6 °C | Sunflower | Average temperature less 6 °C, for each day, added up. Colder days count as zero |
| Average temperature | Wine grapes | Average of the daily high and low |

Maize heat units for one day are the average of a day part and a night part. Neither can go below zero:

- Day part = 3.33 × (high − 10) − 0.084 × (high − 10)²
- Night part = 1.8 × (low − 4.4)

These are the same as Ontario heat units.

::: {.callout-note collapse="true"}
## A small correction for using monthly averages

The heat unit formula is meant for daily temperatures, but we have monthly averages. We compared the two for three seasons of daily model weather (2010 to 2012) at all 12 points, and add the average gap back to every day of the month:

{{< include _tables/method-heat-correction.md >}}
:::

### Worked example: soya in Norfolk over the next 10 years

The rule needs 16 of the 20 years (8 in 10) to reach a cut-off: 2,600 heat units for "suits", 2,300 for "possible".

::: {.wide-table}
{{< include _tables/method-example-warmth.md >}}
:::

The futures split four and four. Fewer than 6 agree, so we show "too close to call".

Code: [warmth.py](https://github.com/kitmacleod/future-cropping-options/blob/main/src/cropping_options/warmth.py) and [rules.py](https://github.com/kitmacleod/future-cropping-options/blob/main/src/cropping_options/rules.py)

## Step 5: Is there enough water in the soil?

Wheat and potatoes are judged on water. We compare what the crop needs from the soil in an average summer with what the soil can give.

**What the crop needs**, in mm, comes from the 1988 land classification guidelines. *Rain* is April to September rainfall in mm. *Warmth* is April to September day degrees above 0 °C. Both are averaged over the 20 years first.

- Wheat: 325.4 − 162.3 × log₁₀(rain) + 0.08022 × warmth
- Potatoes: 326.4 − 196.5 × log₁₀(rain) + 0.1127 × warmth

**What the soil gives** also comes from the guidelines. The results use two example soils, not mapped ones, both without stones: a deep clay loam and a deep loamy sand. Wheat is taken to root to 1.2 m and potatoes to 0.7 m.

{{< include _tables/method-soils.md >}}

The figures for each soil layer are in [the soils file](https://github.com/kitmacleod/future-cropping-options/blob/main/rules/soils.toml).

### Worked example: winter wheat in Norfolk now

{{< include _tables/method-example-water.md >}}

The rule allows up to 20 mm short for "suits" and up to 50 mm short for "possible".

Code: [rules.py](https://github.com/kitmacleod/future-cropping-options/blob/main/src/cropping_options/rules.py)

## Step 6: Do the futures agree?

Each future gets its own rating. If at least 6 of the 8 agree, we show that rating and the count, such as "Suits, 7 of 8". Otherwise we show "too close to call" and the split.

The count shows how far the futures agree. It is not the chance of a crop succeeding.

Code: [results.py](https://github.com/kitmacleod/future-cropping-options/blob/main/src/cropping_options/results.py)

## Step 7: Summer dryness and irrigation

1. Estimate monthly evaporation from grass, using temperature (the Hargreaves method).
2. Scale it to the fuller Penman-Monteith method, which also uses sun, wind and humidity. The scaling is 0.88 to 1.02 depending on the place, and comes from one of the 8 futures.
3. Start each year with wet soil. Each month, add evaporation and take off rain. The shortage cannot go below zero.
4. Take the driest point of each year, and average it over the 20 years.
5. Look up the irrigation need for that dryness in Table 1.8 of [Environment Agency report W157](https://assets.publishing.service.gov.uk/media/5a7c8056ed915d6969f45519/str-w157-e-e.pdf), for a medium soil. Our copy is in [the irrigation file](https://github.com/kitmacleod/future-cropping-options/blob/main/rules/irrigation-need.toml).

::: {.callout-note collapse="true"}
## The evaporation formulas

Hargreaves, in mm a day:

0.0023 × sunlight × (average temperature + 17.8) × √(high − low)

*Sunlight* is what reaches the top of the atmosphere at that latitude and time of year, given as the mm of water it could evaporate.

Penman-Monteith is longer. We follow the [United Nations FAO guide, Paper 56](https://www.fao.org/4/x0490e/x0490e00.htm), and the code gives the guide's formula number beside each part.

The scaling is April to September evaporation by Penman-Monteith, divided by the same by Hargreaves. It uses model weather for 2006 to 2025 from the high emissions future, version 01.
:::

### Worked example: Norfolk in 2025

{{< include _tables/method-example-dryness.md >}}

The driest point is the largest figure in the last column. 2025 was much drier than the 20-year average shown on the [Water](water.qmd) page.

Code: [water.py](https://github.com/kitmacleod/future-cropping-options/blob/main/src/cropping_options/water.py)

## Step 8: Test the rules against real farms

We compare each rule with what farms report, using farming magazines, trade bodies and growers' own pages that anyone can read without paying. Farm reports never set a rule. They show where one may be wrong, as happened with sunflower.

The [Evidence](evidence.qmd) page has the reports for each crop and what we did about them.

## Choices we made ourselves

These are our own judgement. Different choices would change some ratings.

| Choice | What we used |
| --- | --- |
| Share of years that must be warm enough | 8 in 10. For sunflower, "possible" needs 5 in 10 |
| Soya season | 16 May to 30 September |
| Futures that must agree | 6 of 8 |
| Soils | One deep clay loam and one deep loamy sand, without stones |
| Turning land grades into ratings | The 1988 guidelines grade land. Reading their dryness limits as "suits" and "possible" is our choice |
| Soil at the start of each year | Fully wet. A dry autumn does not carry over |
| Evaporation scaling | Worked out for 2006 to 2025 and kept the same in future |

The [limitations page](limitations.qmd) says what these choices could hide.

## Checks we made

- **Heat units.** Working from monthly averages came within 7% of daily figures over April to October, in every place and year tested.
- **Soya.** The pattern agrees with a separate Rothamsted study.
- **Evaporation formulas.** Both match worked examples in the FAO guide to within 2%. Those are for Lyon, Brussels and Bangkok, because the guide publishes both the weather and the right answer for them. The physics is the same in the UK.
- **Evaporation in the UK.** For RAF Marham in Norfolk, a [Cranfield study](https://dspace.lib.cranfield.ac.uk/bitstream/1826/10661/1/Scale_impacts_on_spatial_variability_in_reference_evapotranspiration-2015.pdf) gives 535 mm for April to September, averaged over 1981 to 2010. At our Norfolk point, about 35 km away, the 8 model runs give 487 to 529 mm for the same years.
- **Evaporation from recorded weather.** For 2006 to 2025, recorded weather gives 600 mm at the Norfolk point and the model runs give 514 to 551 mm. So "now" dryness there may be a little too high.
- **Dryness.** For 1981 to 2000 the method gives 164 to 209 mm at our Norfolk point. The report puts a farm near Thetford at about 200 mm for its period. This used the climate model's weather, not recorded weather, so it does not check the "now" figures.
- **Recorded against modelled dryness.** For 2006 to 2025, recorded weather gives 291 mm at the Norfolk point and the 8 model runs give 192 to 267 mm. In Cambridgeshire and Norfolk the recorded figure is above every run. Elsewhere in England it falls within or just below their range.
- **5 years against 10.** The projected difference was about 0.1 °C, too small to show separately. Ordinary variation from year to year is about 0.8 °C.

Code: [method_checks.py](https://github.com/kitmacleod/future-cropping-options/blob/main/checks/method_checks.py). The soya comparison was made by reading the study, not by code.

## Run it yourself

Everything needed is in the [project on GitHub](https://github.com/kitmacleod/future-cropping-options), including the weather for the 12 points. The [read-me page](https://github.com/kitmacleod/future-cropping-options#readme) has the commands. A full run takes a few seconds.

You can change a cut-off in the rules file, run it again and see which ratings move. Automatic tests check that the published tables still match the rules. Others work out sample results a second way, to catch mistakes in the code itself.

You can also download [every rating](https://github.com/kitmacleod/future-cropping-options/blob/main/data/ratings.csv) and [the water figures](https://github.com/kitmacleod/future-cropping-options/blob/main/data/irrigation-need.csv) as spreadsheets.

Weather data: HadUK-Grid (Met Office) and CHESS-SCAPE (UK Centre for Ecology & Hydrology), both under the Open Government Licence. The code is under the [MIT licence](https://github.com/kitmacleod/future-cropping-options/blob/main/LICENSE), which does not cover the weather data.

## Where to go next

::: {.next-steps}
- [**See the evidence**<br>Sources and farm reports for each crop](evidence.qmd)
- [**Know the limits**<br>Where the method is weak](limitations.qmd)
- [**What has changed**<br>Versions and changes to the rules](changelog.qmd)
:::
