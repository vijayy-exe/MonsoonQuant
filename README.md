<img src="docs/assets/logo.svg" width="72" alt="">

# MonsoonQuant

**What is a monsoon worth?** In 2026 an Indian exchange, NCDEX, began trading futures on rain in Chennai and Mumbai. MonsoonQuant works out what those contracts are worth and who they can protect.

[**Open the live page**](https://vijayy-exe.github.io/MonsoonQuant/) and run 10,000 monsoons in your browser. There is nothing to install.

[![ci](https://github.com/vijayy-exe/MonsoonQuant/actions/workflows/ci.yml/badge.svg)](https://github.com/vijayy-exe/MonsoonQuant/actions/workflows/ci.yml)

![10,000 simulated Chennai seasons in blue, with the real 2026 season in orange](web/public/og.png)

## What it found

- **The plain average beat every forecasting model.** Five models, two of them machine learning, were tested against "this year will be like the others" over 65 seasons of Chennai rain. All five did worse, by 3% to 20%, and the 90% range for each stays below zero.
- **Three months, three different bets.** Before the 2026 season, nine past seasons in ten put Chennai's October contract between 772 and 1,204 mm, and December's between 534 and 1,558 mm.
- **A hedge works in the city and fades inland.** The Chennai contract moves with 92% of the year to year swing in rain at Chennai, 54% at Kanchipuram and 21% at Nellore.
- **The simulator looks like the real thing.** Real Chennai seasons bring 894 mm of rain on average and simulated ones 910 mm. One real season in twenty brings more than 1,477 mm, against 1,488 mm simulated.

These come from 75 seasons of daily rain, 1951 to 2025, and the 2026 season up to 25 December.

## What I got wrong first

An earlier version said the best hedge for this market was to sell without limit, and presented that as a discovery. It was a bug. The formula left out the price you pay for the contract, and it had buying and selling the wrong way round. It also gave every contract month the same price. The fixes, and tests that fail if the mistakes come back, are described in [docs/CORRECTIONS.md](docs/CORRECTIONS.md).

## How it works

1. **Index.** Rebuilds the exchange's rain index day by day from its published rules.
2. **Price.** Takes every past season's weather from today to the settlement day and averages where the index would end.
3. **Simulate.** Each day is wet or dry depending on the day before, and wet days draw an amount. The C++ core runs a million 92-day seasons in about a second on a laptop. The browser runs the same generator, and a test checks that both give the same seasons for the same seed.
4. **Hedge.** Finds how many lots to buy or sell to steady a business's losses or soften its worst years.
5. **Seal.** Each forecast is stored with a hash of its contents and of the one before it, so an edit breaks the chain.

## Run it

The live page needs only [Node](https://nodejs.org) and pnpm:

```bash
cd web && pnpm install && pnpm build:site
python3 -m http.server 3222 --directory .next-site
```

The Python engines need [uv](https://docs.astral.sh/uv/) and a C++20 compiler:

```bash
make bootstrap
uv run pytest tests/unit tests/golden tests/property tests/statistical
uv run mq ledger verify --files      # check the sealed forecasts
```

The rainfall files are not in this repository, because their licence does not clearly allow passing them on. With Postgres running (`make dev`), `mq run backfill` downloads them from the India Meteorological Department and `mq run daily` adds the latest day. Then `mq research snapshot` rebuilds every number on the live page.

There is also a REST API and a dashboard for working with it, which need Postgres (`make dev`). See [docs/methods/api.md](docs/methods/api.md).

## Limits

- Rain comes from the 25 km IMD grid. The exchange settles on its own gauges, and for Chennai the grid runs about 8% drier. Both Mumbai gauges fall in one grid square.
- The contracts are new and barely traded. A fair value is not a price someone will give you.
- The plain average's 90% ranges held 82% of outcomes, so they are a little too narrow.
- Eight of the twelve sealed forecasts were kept on my computer until 26 December 2026. Only the first four can be shown to be from October.
- The businesses in the hedge examples are invented. Trading costs, margin and tax are left out.

This is research and not advice to trade. It is not affiliated with NCDEX, IMD or NOAA.

## Where things are

| | |
|---|---|
| `src/mq` | the engines, API and command line |
| `core` | the C++ simulator |
| `web` | the live page and the dashboard |
| `ledger` | the sealed forecasts |
| `paper/preprint.md` | the write-up |
| `docs/methods` | a note on each part |

Code is under the [MIT licence](LICENSE).
