# Corrections, 26 December 2026

The project was re-checked from the formulas up. These things were wrong in what had been published. Older notes in `docs/PROGRESS.md` and `docs/STATUS.md` are a dated log and still contain the old numbers.

## 1. The hedge left out the futures price

A futures position earns `lots x multiplier x (settlement - price)`. The code used `lots x multiplier x settlement`. The rain index is always positive, so under that error a bigger short always looked better. The README, paper and API called this "a real structural finding": that no best hedge exists for this contract without a position limit.

It was the bug. With the price included, the problem has an ordinary answer. `mq.risk.cvar` now requires a futures price.

Test: `test_an_index_that_is_always_positive_still_has_a_finite_hedge`.

## 2. Buying and selling were the wrong way round

The exposure was a loss, and the formula was the one for a profit. A business that loses money when it rains was told to sell rain. It should buy.

Test: `test_whoever_loses_when_it_rains_buys_and_whoever_loses_in_a_drought_sells`.

## 3. Every contract month had the same price

October, November and December follow the same index and settle on different days. All three were given the value and range of the whole season. `mq.index.settlement` now prices each month to its own settlement day.

Test: `test_later_months_are_more_uncertain`.

## 4. The example losses were the same nearly every year

The loss shapes started at tens of millimetres, but the contracts settle on a whole season, which always passes that. Most years sat at the maximum loss, and a loss that never changes cannot be hedged. The shapes now scale to the location's normal season.

Test: `test_season_exposures_vary_from_one_season_to_the_next`.

## 5. The sample was 31 seasons

It used 1991 to 2020 and 2023. It now uses all 75 seasons from 1951 to 2025. The forecasting result is the same and firmer: no model beats the plain average. Each comparison now carries a 90% range from resampling whole seasons, since the forecasts inside a season share one outcome.

## 6. The index started from the wrong level

The exchange starts the Chennai index at its published 998.25 mm. The code started it at the gridded rain total, about 917 mm. The paper also said the gap between the grid and the exchange could not be measured. For the season total it can: the grid is 8% lower for Chennai and 2% higher for Mumbai.

## 7. Smaller things

- The spread between simulated seasons was calibrated on 91 days from the day of the request, against the spread of whole seasons. It now uses the whole season.
- `mq ledger verify` passed only when the database server ran in UTC, because the hash included the timestamp in the server's own zone. No ledger row was changed.
- The gamma distribution was scored unfairly. Its fit sometimes collapsed onto the smallest season when one was left out. With the fit repaired, gamma scores best of the seven, by a margin too small to matter.
- The tail hedge looked at only seven whole-lot positions near its first answer and could miss the best one.
- The public ledger had four of the twelve forecasts. The other eight were exported on 26 December 2026, so only the first four carry public proof of their date.
