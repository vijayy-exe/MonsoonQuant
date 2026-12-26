# Pricing and hedging India's exchange-traded rainfall futures

*MonsoonQuant working paper, revised 26 December 2026. Research, not advice to trade. An earlier version contained errors that changed its conclusions on hedging. They are listed in [docs/CORRECTIONS.md](../docs/CORRECTIONS.md).*

## Summary

In 2026 the exchange NCDEX listed futures on seasonal rain in Chennai and Mumbai. This paper rebuilds the index they settle on, prices each contract month from 75 seasons of daily rain, tests whether anything can forecast the rest of a Chennai season better than an average of past seasons, and measures who the contract can protect.

1. No forecasting model beat the plain average. Five were tested over 65 seasons, and all five did worse by 3% to 20%.
2. The listed months need separate prices. At the start of the 2026 season the October contract's 90% range was 772 to 1,204 mm, and December's was 534 to 1,558 mm.
3. The contract tracks rain well at Chennai and poorly at a distance. It moves with 92% of the year to year swing at the city, 54% at Kanchipuram and 21% at Nellore.

## 1. The contracts

Each contract pays ₹50 for every millimetre of an index. The index starts at a published level, the long-period average for the season, and each day moves by the rain that fell minus the rain that is normal for that day. Rain is the average of two gauges.

| | Chennai | Mumbai |
|---|---|---|
| Season | 1 September to 31 December | 1 June to 30 September |
| Starting level | 998.25 mm | 2,206.7 mm |
| Years behind the normals | 1971 to 2020 | 1991 to 2020 |
| Months listed | October, November, December | June, July, August, September |

All months of a season follow the same index. A month settles on the index at its own expiry, so an October contract knows nothing of November's rain. Terms come from NCDEX's published documents (`docs/VERIFY.md`).

## 2. Data

- **Rain:** the India Meteorological Department's 0.25 degree daily grid, 1951 to 2025, plus daily files for 2026 up to 25 December.
- **Oceans:** monthly indices for El Niño (ONI) and the Indian Ocean Dipole (DMI).
- **Exchange prices:** two days of settlement prices from October 2026, downloaded by hand. No trades had taken place on them.

Reads go through one layer that takes a date and returns nothing later than it.

The exchange uses its own gauges, and this project uses the grid. For the season total the grid is 8% below the published Chennai average (917 against 998 mm) and 2% above Mumbai's (2,261 against 2,207 mm). The index here starts at the published level and uses the grid's own normals, so a steady bias cancels. Day to day differences between grid and gauge do not, and they have not been measured. Both Mumbai gauges fall in one grid square.

## 3. Pricing

**From past seasons.** On any day, take the index so far. For each of the 75 past seasons add that year's rain minus normal from the next day to the expiry. The mean is the fair value and the 5th and 95th percentiles give the range.

**Choosing a distribution.** Seven candidates were fitted to the 75 season-end Chennai values and scored by leaving out one season at a time. The mean score error (CRPS) runs from 175.4 mm for the best, a gamma distribution, to 183.4 mm for the worst, which sorts seasons by El Niño. The first six are within 1.3 mm of each other, too close to separate.

**From simulation.** A day is wet or dry with a chance that depends on the date and on whether the day before was wet. A wet day's rain is drawn from a gamma distribution. Independent days make seasons too alike, so each simulated season also draws one multiplier shared by all its days. Its spread is set to match the spread of real seasons.

| Rain in the whole season, mm | Real, 75 seasons | Simulated |
|---|---|---|
| Chennai mean | 894 | 910 |
| Chennai 5th to 95th percentile | 453 to 1,477 | 472 to 1,488 |
| Mumbai mean | 2,202 | 2,165 |
| Mumbai 5th to 95th percentile | 1,361 to 3,184 | 1,416 to 3,102 |

The spread was fitted to these seasons, so agreement there is expected. The shape was not.

The C++ version uses a counter-based random generator (Philox4x32-10). It gives the same output for any number of threads. The browser version is a separate implementation in TypeScript, and a test checks that it matches the C++ path for path.

## 4. Forecasting

On each issue day the task is to forecast the rain still to come in Chennai's season. A model may use only earlier years. There are 65 test seasons and 7,865 forecasts per model.

| Model | Mean CRPS, mm | Against the average | 90% range | 90% interval held |
|---|---|---|---|---|
| Plain average of past seasons | 130.0 | | | 82% |
| Weighted by ocean state | 134.4 | −3.4% | −6.2 to −1.1 | 80% |
| Sorted by El Niño | 134.6 | −3.6% | −6.3 to −0.9 | 74% |
| Machine learning (LightGBM quantiles) | 144.1 | −10.9% | −15.9 to −6.4 | 72% |
| The same, recalibrated | 150.9 | −16.1% | −21.9 to −11.1 | 80% |
| Five closest seasons | 155.8 | −19.9% | −25.2 to −15.4 | 56% |

Lower CRPS is better. Forecasts within a season share one outcome, so the ranges come from resampling whole seasons.

Each model spends data on a relationship that 75 seasons do not support strongly enough. The settings were not tuned against this test. The result covers these models, these inputs and this contract. It does not show that Chennai's rain cannot be forecast, and daily weather forecasts were not among the inputs.

The plain average's intervals are themselves too narrow, holding 82% of outcomes where 90% was intended.

## 5. Prices on the exchange

On 5 and 6 October 2026 the exchange's settlement prices for October and November were 3% to 4% above the averages computed here. The standard error of those averages is 17 mm for October and 32 mm for November, so the gaps are one to two standard errors. With no trades behind the prices, this is not evidence of a premium for rain risk. Wang and Esscher transforms, which would measure one, are implemented in `mq.mpr`.

## 6. Hedging

A business loses `L` in a season. It holds `q` index units of futures bought at price `F`, and the index settles at `X`. Its result is

`loss after hedge = L − q (X − F)`

The steadiest result needs `q = Cov(L, X) / Var(X)`, which is positive, a purchase, for anyone who loses when it rains. Softening the worst years means minimising the average loss in the worst 5% of seasons, which depends on `F`.

**Example.** An invented delivery business at 13.50 N, 79.75 E loses up to ₹10 lakh in a wet season. Chosen and measured on the same 75 seasons:

| Aim | Position | Effect |
|---|---|---|
| Steady every year | buy 8 lots | variance of losses down 43% |
| Soften the worst years | buy 10 lots | average worst-5% loss from ₹7.5 lakh to ₹5.4 lakh |

Measuring a hedge on the seasons that chose it flatters it. The public page instead leaves each season out, chooses the hedge from the other 74, and applies it to the season left out.

**Distance.** Across the twelve grid squares around Chennai, correlation between local rain and the index runs from 0.96 beside the gauges to 0.74 at the weakest square.

**Cover with a trigger.** For the same business, a policy that starts paying at 934 mm cuts the share of seasons with a large unprotected loss from 25% to 1%. It pays out in about half of all seasons. The trigger was limited to values above the median, because otherwise the search picks a policy that nearly always pays.

## 7. The sealed forecasts

Each forecast is stored with a SHA-256 hash of its contents and of the row before it. Changing a row breaks every later hash. There are twelve rows from October 2026. The first four were committed to the public repository that month. The other eight were published on 26 December, so the chain shows they agree with each other, not when they were made. Two of the first four were built from one season of data by mistake and are kept.

## 8. Limits

- 75 seasons is a small sample for rare events. The worst 5% is about four seasons.
- Past seasons are weighted equally, with no allowance for a changing climate.
- The grid stands in for the exchange's gauges.
- The businesses are invented. Costs, margin and tax are left out.
- The contracts are new and barely traded.

## 9. Reproducing this

`mq research reproduce` writes the figures in sections 3, 4 and 6 to `research/figures`, and `mq research snapshot` writes those on the public page. Both need the rainfall files, which are not in the repository because their licence does not clearly allow it. `mq run backfill` downloads them. `mq ledger verify --files` checks the seals and needs nothing else.
