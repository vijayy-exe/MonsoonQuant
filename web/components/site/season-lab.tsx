"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { simulateSeason, type SimParams } from "@/lib/engine/simulate";
import { type Contract, dayIndex, dayOf, longDate, num, rupees, shortDate, snapshot } from "@/lib/snapshot";
import { useWidth } from "./use-width";

const SEASONS = 10_000;
const PER_FRAME = 160;
const BINS = 48;

/** `lo` and `hi` hold the 5% and 95% points for each day still to come. */
type Result = { mean: number; lo: number[]; hi: number[]; ms: number };

const quantile = (sorted: Float32Array, q: number) => {
  const at = q * (sorted.length - 1);
  const i = Math.floor(at);
  return sorted[i] + (sorted[Math.min(i + 1, sorted.length - 1)] - sorted[i]) * (at - i);
};

/** The simulator's inputs for the days still to come. */
function fromDay(c: Contract, day: number, last: number): SimParams {
  const cut = (x: number[]) => x.slice(day, last + 1);
  return {
    p01: cut(c.sim.p01),
    p11: cut(c.sim.p11),
    meanAmt: cut(c.sim.meanAmt),
    lpa: cut(c.sim.lpa),
    shape: c.sim.shape,
    overdispersion: c.sim.overdispersion,
  };
}

export function SeasonLab() {
  const [code, setCode] = useState<"RAINCHNNAI" | "RAINMUMBAI">("RAINCHNNAI");
  const c = snapshot.contracts[code];
  const [monthAt, setMonthAt] = useState(2);
  const month = c.months[Math.min(monthAt, c.months.length - 1)];
  const last = dayIndex(c, month.settles_on);
  const [day, setDay] = useState(35);
  const today = Math.min(day, last);
  const [shown, setShown] = useState(false);
  const [run, setRun] = useState(0);
  const [result, setResult] = useState<Result | null>(null);
  const [hover, setHover] = useState<number | null>(null);

  const [box, width] = useWidth<HTMLDivElement>(960);
  const height = width < 640 ? 340 : 440;
  const canvas = useRef<HTMLCanvasElement>(null);
  const bars = useRef<HTMLCanvasElement>(null);

  const plot = useMemo(() => {
    const left = 46;
    const right = width - (width < 640 ? 62 : 130);
    const top = 14;
    const bottom = height - 30;
    const lo = Math.floor((Math.min(...c.band["5"], ...c.index) - 260) / 100) * 100;
    const hi = Math.ceil((Math.max(...c.band["95"], ...c.index) + 260) / 100) * 100;
    // Position 0 is the evening before the season starts.
    const x = (i: number) => left + ((right - left) * i) / (last + 1);
    const y = (v: number) => bottom - ((bottom - top) * (v - lo)) / (hi - lo);
    return { left, right, top, bottom, lo, hi, x, y };
  }, [c, width, height, last]);

  const start = today > 0 ? c.index[today - 1] : c.anchor;

  useEffect(() => {
    const el = canvas.current;
    const g = el?.getContext("2d");
    if (!el || !g) return;
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    el.width = width * ratio;
    el.height = height * ratio;
    g.setTransform(ratio, 0, 0, ratio, 0, 0);
    const css = getComputedStyle(el);
    const ink = css.getPropertyValue("--model").trim();

    const days = last + 1 - today;
    const p = fromDay(c, today, last);
    const rain = new Float64Array(days);
    const before = today > 1 ? c.index[today - 1] - c.index[today - 2] + c.sim.lpa[today - 1] : 0;
    const store = new Float32Array(SEASONS * days);
    const bins = new Uint32Array(BINS);
    const seed = 2026 + run * 7919;
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const { x, y, lo, hi, right, top, bottom } = plot;
    let done = 0;
    let sum = 0;
    let spent = 0;
    let frame = 0;

    g.beginPath();
    g.rect(plot.left, top, right - plot.left, bottom - top);
    g.clip();
    g.strokeStyle = ink;
    g.lineWidth = 0.7;

    const step = () => {
      const until = Math.min(SEASONS, done + (calm ? SEASONS : PER_FRAME));
      const t0 = performance.now();
      for (let s = done; s < until; s++) {
        simulateSeason(p, seed, s, before > 0.3, rain);
        let level = start;
        for (let i = 0; i < days; i++) {
          level += rain[i] - p.lpa[i];
          store[s * days + i] = level;
        }
        sum += level;
        const bin = Math.floor(((level - lo) / (hi - lo)) * BINS);
        if (bin >= 0 && bin < BINS) bins[bin]++;
      }
      spent += performance.now() - t0;
      // Every season is counted. Every fourth is drawn, which looks the same.
      g.beginPath();
      for (let s = done; s < until; s += 4) {
        g.moveTo(x(today), y(start));
        for (let i = 0; i < days; i++) g.lineTo(x(today + i + 1), y(store[s * days + i]));
      }
      g.globalAlpha = 0.05;
      g.stroke();
      done = until;

      drawBars(bins);
      if (done < SEASONS) frame = requestAnimationFrame(step);
      else {
        const column = new Float32Array(SEASONS);
        const low: number[] = [];
        const high: number[] = [];
        for (let i = 0; i < days; i++) {
          for (let s = 0; s < SEASONS; s++) column[s] = store[s * days + i];
          column.sort();
          low.push(quantile(column, 0.05));
          high.push(quantile(column, 0.95));
        }
        setResult({ mean: sum / SEASONS, lo: low, hi: high, ms: spent });
      }
    };

    const drawBars = (count: Uint32Array) => {
      const side = bars.current;
      const b = side?.getContext("2d");
      if (!side || !b) return;
      side.width = width * ratio;
      side.height = height * ratio;
      b.scale(ratio, ratio);
      b.fillStyle = ink;
      const most = Math.max(...count);
      const tall = (bottom - top) / BINS;
      count.forEach((n, k) => {
        const long = ((width - right - 10) * n) / most;
        b.fillRect(right + 8, bottom - (k + 1) * tall + 1, long, Math.max(1, tall - 1.5));
      });
    };

    if (days > 0) frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [c, today, last, start, run, width, height, plot]);

  const real = (upto: number) =>
    [`M${plot.x(0)},${plot.y(c.anchor)}`]
      .concat(c.index.slice(0, upto).map((v, i) => `L${plot.x(i + 1)},${plot.y(v)}`))
      .join("");
  const known = Math.min(c.index.length, last + 1);
  const endValue = c.index[known - 1];
  const history = month.by_day[Math.min(today, month.by_day.length - 1)];
  const settledNow = today > last;

  const ticks = useMemo(() => {
    const step = plot.hi - plot.lo > 2000 ? 500 : 250;
    const out = [];
    for (let v = Math.ceil(plot.lo / step) * step; v <= plot.hi; v += step) out.push(v);
    return out;
  }, [plot]);
  const monthTicks = useMemo(() => {
    const out: number[] = [];
    for (let i = 0; i <= last; i++) if (dayOf(c, i).getUTCDate() === 1) out.push(i);
    return out;
  }, [c, last]);

  const change = (fn: () => void) => {
    setResult(null);
    fn();
  };

  const tip = (() => {
    if (hover === null) return null;
    const i = hover;
    const lines = [longDate(dayOf(c, i))];
    if (i < today || (shown && i < known)) lines.push(`Really: ${num(c.index[i])} mm`);
    if (i >= today && result) {
      lines.push(`Simulated: ${num(result.lo[i - today])} to ${num(result.hi[i - today])} mm`);
    }
    return { x: plot.x(i + 1), lines };
  })();

  return (
    <div className="lab">
      <div className="controls">
        <div className="seg" role="group" aria-label="City">
          {(["RAINCHNNAI", "RAINMUMBAI"] as const).map((k) => (
            <button
              key={k}
              type="button"
              aria-pressed={k === code}
              onClick={() =>
                change(() => {
                  setCode(k);
                  setMonthAt(snapshot.contracts[k].months.length - 1);
                  setDay(35);
                  setShown(false);
                })
              }
            >
              {snapshot.contracts[k].city}
            </button>
          ))}
        </div>
        <div className="seg" role="group" aria-label="Contract month">
          {c.months.map((m, i) => (
            <button
              key={m.name}
              type="button"
              aria-pressed={m === month}
              onClick={() => change(() => setMonthAt(i))}
            >
              {m.name}
            </button>
          ))}
        </div>
        <label className="slide">
          <span>
            Stand on <b>{today === 0 ? `the eve of ${longDate(dayOf(c, 0))}` : longDate(dayOf(c, today - 1))}</b>
          </span>
          <input
            type="range"
            min={0}
            max={Math.min(last, c.index.length)}
            value={today}
            onChange={(e) => change(() => setDay(Number(e.target.value)))}
          />
        </label>
      </div>

      <div className="stage" ref={box} style={{ height }}>
        <canvas ref={canvas} style={{ width, height }} aria-hidden="true" />
        <canvas ref={bars} style={{ width, height }} aria-hidden="true" />
        <svg
          width={width}
          height={height}
          role="img"
          aria-label={`${SEASONS.toLocaleString()} simulated ${c.city} seasons from ${longDate(dayOf(c, Math.max(0, today - 1)))}${result ? `, averaging ${num(result.mean)} mm` : ""}`}
          onPointerMove={(e) => {
            const at = e.clientX - e.currentTarget.getBoundingClientRect().left;
            const i = Math.round(((at - plot.left) / (plot.right - plot.left)) * (last + 1)) - 1;
            setHover(i >= 0 && i <= last ? i : null);
          }}
          onPointerLeave={() => setHover(null)}
        >
          {ticks.map((v) => (
            <g key={v}>
              <line className="grid" x1={plot.left} x2={plot.right} y1={plot.y(v)} y2={plot.y(v)} />
              <text className="tick" x={plot.left - 8} y={plot.y(v) + 4} textAnchor="end">
                {v}
              </text>
            </g>
          ))}
          {monthTicks.map((i) => (
            <text key={i} className="tick" x={plot.x(i)} y={height - 9}>
              {shortDate(dayOf(c, i))}
            </text>
          ))}
          {result && (
            <line className="fair" x1={plot.right} x2={width} y1={plot.y(result.mean)} y2={plot.y(result.mean)} />
          )}
          {today > 0 && <path className="real" d={real(today)} />}
          {shown && <path className="real later" d={real(known)} />}
          <circle className="now" cx={plot.x(today)} cy={plot.y(start)} r={5} />
          {shown && known > today && (
            <circle className="now" cx={plot.x(known)} cy={plot.y(endValue)} r={5} />
          )}
          {tip && <line className="cross" x1={tip.x} x2={tip.x} y1={plot.top} y2={plot.bottom} />}
        </svg>
        {tip && (
          <div className="tip" style={tip.x > width / 2 ? { right: width - tip.x + 10 } : { left: tip.x + 10 }}>
            {tip.lines.map((l, i) => (
              <div key={l} className={i === 0 ? "tip-head" : ""}>
                {l}
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="key">
        <span>
          <i className="swatch model" /> {SEASONS.toLocaleString("en-IN")} simulated seasons
        </span>
        <span>
          <i className="swatch real" /> The real 2026 season
        </span>
        <span className="unit">Rain index, mm</span>
      </div>

      <div className="answers" aria-live="polite">
        <div>
          <p className="label">One {month.name} contract is worth</p>
          <p className="big">{result ? rupees(result.mean * c.multiplier) : settledNow ? rupees(endValue * c.multiplier) : "…"}</p>
          <p className="note">
            {result ? `${num(result.mean)} mm at ₹${c.multiplier} a mm` : "Simulating"}
          </p>
        </div>
        <div>
          <p className="label">Nine seasons in ten end between</p>
          <p className="big">{result ? `${num(result.lo[last - today])} and ${num(result.hi[last - today])}` : "…"}</p>
          <p className="note">
            {result ? `Worked out on your device in ${(result.ms / 1000).toFixed(1)} seconds` : "Simulating"}
          </p>
        </div>
        <div>
          <p className="label">The same days in 75 past seasons say</p>
          <p className="big">{num(history[1])} mm</p>
          <p className="note">
            {num(history[2])} to {num(history[3])} nine times in ten
          </p>
        </div>
      </div>

      <div className="actions">
        <button type="button" className="primary" onClick={() => setShown((v) => !v)}>
          {shown ? "Hide what happened" : "Show what really happened"}
        </button>
        <button type="button" className="plain" onClick={() => change(() => setRun((r) => r + 1))}>
          Simulate again
        </button>
        {shown && (
          <p className="outcome">
            {month.settled
              ? `${c.city}'s ${month.name} index finished at ${num(endValue)} mm.`
              : `${c.city}'s index stood at ${num(endValue)} mm on ${longDate(new Date(snapshot.as_of))}. This one settles on ${longDate(new Date(month.settles_on))}.`}
          </p>
        )}
      </div>
    </div>
  );
}
