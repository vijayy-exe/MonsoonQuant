import { ThemeToggle } from "@/components/theme-toggle";
import { longDate, num, rupees, snapshot } from "@/lib/snapshot";
import { Contest } from "./contest";
import { HedgeLab } from "./hedge-lab";
import { Ledger } from "./ledger";
import { LogoMark } from "./logo";
import { Months } from "./months";
import { Reach } from "./reach";
import { SeasonLab } from "./season-lab";
import "./site.css";

const REPO = "https://github.com/vijayy-exe/MonsoonQuant";
const chennai = snapshot.contracts.RAINCHNNAI;
const { contest } = snapshot;

export function Site() {
  const { real, simulated } = chennai.sim.check;
  return (
    <div className="site">
      <header>
        <a className="brand" href="#top">
          <LogoMark />
          MonsoonQuant
        </a>
        <nav aria-label="Sections">
          <a href="#hedge">Hedge</a>
          <a href="#forecast">Forecasts</a>
          <a href="#sealed">Sealed record</a>
          <a href={REPO}>Code</a>
        </nav>
        <ThemeToggle />
      </header>

      <main id="top">
        <section className="hero">
          <h1>What is a monsoon worth?</h1>
          <p className="lead">
            In 2026 an Indian exchange began trading rain. A contract gains or loses ₹50 with every millimetre that falls
            on Chennai or Mumbai. This works out what one is worth, by running 10,000 monsoons in front of you.
          </p>
          <SeasonLab />
        </section>

        <section>
          <h2>Three months, three different bets</h2>
          <p>
            Chennai&apos;s October, November and December contracts follow the same rain and stop on different days.
            October closes with half the season still to come. December waits for all of it, so its price stays uncertain
            for longest. Each range below narrows to a point on the day its contract settles.
          </p>
          <Months />
        </section>

        <section id="hedge">
          <h2>Who should buy rain, and how much?</h2>
          <p>
            If rain costs you money, you buy the contract, and it pays you in the years that hurt. If drought costs you
            money, you sell it. Pick a business and see what the hedge would have done in every season since 1951.
          </p>
          <HedgeLab />
          <p className="small">
            A hedge is not free money: in years without damage it often costs something, and that is the price of the
            smaller bad years. The rain is real and the businesses are invented. Each season is judged with a hedge chosen from the other 74,
            so no year gets to help pick its own answer. Trading costs, margin and tax are not included.
          </p>
        </section>

        <section>
          <h2>Move inland and the hedge fades</h2>
          <p>
            The contract settles on two gauges in the city. The further away you are, the less your rain has to do with
            theirs. The percentage is how much of the year to year swing in local rain moves with the contract.
          </p>
          <Reach />
        </section>

        <section id="forecast">
          <h2>Five forecasting models lost to a plain average</h2>
          <p>
            I tested six ways to forecast the rest of a Chennai season, over {contest.test_seasons} seasons and{" "}
            {num(contest.forecasts)} forecasts, each made using only earlier years. Nothing beat assuming this year will be
            like the others. The bars show 90% ranges, and none of them reaches the line.
          </p>
          <Contest />
          <p className="small">
            So the prices here use the plain average. Its ranges are a little too narrow: the ones meant to hold 90% of
            outcomes held {Math.round(contest.models[0].coverage_90 * 100)}%.
          </p>
        </section>

        <section id="sealed">
          <h2>Sealed forecasts, held up against the rain</h2>
          <p>
            In October 2026 I wrote {snapshot.ledger.rows.length} forecasts of the rain still to come in Chennai. Each one
            carries a seal made from its own contents and the seal before it, so changing any of them breaks everything
            after it. Your browser can check that now.
          </p>
          <Ledger />
          <p className="small">
            The first four have been on GitHub since October. The other eight stayed on my computer until 26 December, so
            for those you have only my word for the date. The season ends on 31 December, and one season cannot prove a
            model right.
          </p>
        </section>

        <section className="split">
          <div>
            <h2>What I got wrong first</h2>
            <p>
              An earlier version of this project said the best hedge was to sell without limit, and called it a discovery
              about the market. It was a bug. My formula had left out the price you pay for the contract, and it had buying
              and selling the wrong way round.
            </p>
            <p>
              It also gave October, November and December the same price. All three are fixed, with tests that fail if they
              come back.
            </p>
          </div>
          <div>
            <h2>What it cannot tell you</h2>
            <p>
              Rain here comes from the India Meteorological Department&apos;s 25 km grid, not the exchange&apos;s own gauges,
              and for Chennai the grid runs about 8% drier. These contracts are also new and barely traded, so a fair value
              is not a price someone will give you.
            </p>
            <p>This is research. It is not advice to trade.</p>
          </div>
        </section>

        <section>
          <h2>How it is built</h2>
          <dl className="built">
            <div>
              <dt>75 seasons</dt>
              <dd>of daily rain, 1951 to 2025, checked for gaps before anything uses them.</dd>
            </div>
            <div>
              <dt>One simulator, three languages</dt>
              <dd>
                C++ for speed, NumPy to check it, TypeScript for this page. Given the same seed, the page and the C++ agree on
                every season.
              </dd>
            </div>
            <div>
              <dt>Close to the real thing</dt>
              <dd>
                Real Chennai seasons bring {num(real[0])} mm of rain on average and simulated ones {num(simulated[0])} mm. One in twenty real
                seasons passes {num(real[3])} mm, against {num(simulated[3])} mm simulated.
              </dd>
            </div>
            <div>
              <dt>Open</dt>
              <dd>
                The engines, the tests, the paper and the sealed forecasts are all <a href={REPO}>on GitHub</a>.
              </dd>
            </div>
          </dl>
        </section>
      </main>

      <footer>
        <p>
          Data to {longDate(new Date(snapshot.as_of))} 2026. Rainfall: India Meteorological Department. Ocean indices: NOAA.
          Contract terms: NCDEX. Not affiliated with any of them. One lot is {rupees(chennai.multiplier)} a millimetre.
        </p>
        <p>
          Made by Vijay. <a href={REPO}>Source and methods</a>
        </p>
      </footer>
    </div>
  );
}
