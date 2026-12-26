# MonsoonQuant on one page

In 2026 the exchange NCDEX began trading futures on rain in Chennai and Mumbai. MonsoonQuant works out what they are worth and who they can protect, from 75 seasons of daily rain. It is research and not advice to trade.

**What it has**

- The exchange's rain index, rebuilt day by day from its published rules.
- A separate fair value for each contract month.
- A rainfall simulator in C++, and a second one in TypeScript that gives the same seasons in a browser.
- A forecasting contest over 65 seasons, with a range on every comparison.
- A hedge calculator that says how many lots to buy or sell.
- Forecasts sealed in a hash chain that anyone can check.

**What it found**

- No model beat the plain average of past seasons.
- The Chennai contract moves with 92% of the yearly swing in rain at Chennai and 21% at Nellore.

**What to know**

- It uses the weather department's grid, and the exchange uses its own gauges.
- The contracts are barely traded.
- An earlier version had the hedge wrong. See [CORRECTIONS.md](CORRECTIONS.md).

More in the [README](../README.md) and the [paper](../paper/preprint.md).
