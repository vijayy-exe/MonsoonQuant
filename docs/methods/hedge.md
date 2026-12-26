# Hedging

Code: `mq.risk.hedge`, `mq.risk.cvar`. Rewritten 26 December 2026. The earlier note reported that the best tail hedge for this market is to sell without limit. That came from two errors, described in [CORRECTIONS.md](../CORRECTIONS.md).

## The position

`L` is the loss in a season, `X` the index at settlement, `F` the futures price and `q` the index units held, where a positive `q` is a purchase.

`loss after hedge = L − q (X − F)`

One lot is 50 units, since a contract pays ₹50 per millimetre.

## Steady every year

`q* = Cov(L, X) / Var(X)`. The futures price does not enter, because a constant does not change the variance. A business that loses in the wet buys. One that loses in a drought sells.

## Soften the worst years

This minimises CVaR, the average loss in the worst 5% of seasons. It is solved as a linear program with SciPy's HiGHS, then moved one whole lot at a time while the result improves. The function is convex in `q`, so that finds the best whole number of lots.

The futures price matters here. If `F` is the average of the past settlements, neither side has an edge and the answer is finite. If `F` is left out, the index looks like free money to whoever sells it, since it is always positive.

## Losses

`season_exposure` gives four illustrative shapes: a delivery business and a building site that lose in the wet, a farm that loses in the dry, and an outdoor event. Each is scaled to the normal season at its location. They describe no real business.

## Example

13.50 N, 79.75 E, a delivery business losing up to ₹10 lakh, priced at the average of 75 seasons:

| | Steady | Worst years |
|---|---|---|
| Lots bought | 8 | 10 |
| Effect | variance down 43% | worst-5% loss ₹7.5 lakh to ₹5.4 lakh |

These are measured on the seasons that chose the hedge, so they flatter it. The public page leaves out each season in turn.

`mq.risk.basis` reports a `hedge_ratio` with the same sign: units of index to buy for each unit of local rain.

## Not covered

Costs, margin calls during the season, tax, and whether anyone will trade at the fair price.
