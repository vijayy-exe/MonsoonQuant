"use client";

import { useMemo, useState } from "react";
import { cvar, hedgedLosses, lossAt, minCvarLots, minVarianceLots, type Shape } from "@/lib/engine/hedge";
import { num, rupees, snapshot } from "@/lib/snapshot";
import { useWidth } from "./use-width";

const WHO: { id: string; label: string; shape: Shape; when: string }[] = [
  { id: "delivery", label: "A delivery business", shape: { start: 1, full: 2 }, when: "loses money when it is wetter than normal" },
  { id: "farm", label: "A rain-fed farm", shape: { start: 1, full: 0.4 }, when: "loses money when it is drier than normal" },
  { id: "builder", label: "A builder", shape: { start: 0.9, full: 1.6 }, when: "loses working days in a wet season" },
  { id: "event", label: "An outdoor venue", shape: { start: 1.3, full: 1.5 }, when: "loses bookings in a very wet season" },
];
const MOST = 5000;

export function HedgeLab() {
  const [code, setCode] = useState<"RAINCHNNAI" | "RAINMUMBAI">("RAINCHNNAI");
  const c = snapshot.contracts[code];
  const [who, setWho] = useState(WHO[0]);
  const [placeAt, setPlaceAt] = useState(0);
  const place = c.places[placeAt];
  const [lakh, setLakh] = useState(25);
  const [aim, setAim] = useState<"tail" | "steady">("tail");
  const [premium, setPremium] = useState(0);
  const [box, width] = useWidth<HTMLDivElement>(960);
  const [hover, setHover] = useState<number | null>(null);

  const out = useMemo(() => {
    const keep = place.season_mm.flatMap((v, i) => (v === null ? [] : [i]));
    const rain = keep.map((i) => place.season_mm[i] as number);
    const index = keep.map((i) => c.past_final[i]);
    const years = keep.map((i) => c.years[i]);
    const normal = rain.reduce((a, b) => a + b, 0) / rain.length;
    const loss = rain.map((mm) => lossAt(who.shape, normal, lakh * 1e5, mm));
    const fair = index.reduce((a, b) => a + b, 0) / index.length;
    const best = (l: number[], x: number[], price: number) =>
      aim === "tail" ? minCvarLots(l, x, c.multiplier, price, MOST) : minVarianceLots(l, x, c.multiplier, MOST);
    const direction = Math.sign(minVarianceLots(loss, index, c.multiplier, MOST)) || 1;
    // A buyer pays above fair value and a seller receives below it.
    const price = fair * (1 + (direction * premium) / 100);
    const lots = best(loss, index, price);
    // Each season is judged with a position chosen from the other seasons only.
    const after = loss.map((_, i) => {
      const others = <T,>(a: T[]) => a.filter((__, j) => j !== i);
      const q = best(others(loss), others(index), price);
      return hedgedLosses([loss[i]], [index[i]], q, c.multiplier, price)[0];
    });
    const order = years.map((_, i) => i).sort((a, b) => loss[b] - loss[a] || years[a] - years[b]);
    return { years, loss, after, lots, price, order, before5: cvar(loss), after5: cvar(after) };
  }, [c, place, who, lakh, aim, premium]);

  const h = 230;
  const n = out.order.length;
  const top = Math.max(...out.loss, ...out.after, 1);
  const bottom = Math.min(0, ...out.after);
  const x = (k: number) => ((width - 2) * k) / n;
  const y = (v: number) => 10 + ((h - 20) * (top - v)) / (top - bottom || 1);
  const pick = out.order[Math.min(hover ?? 0, n - 1)];
  const cut = out.before5 > 0 ? 1 - out.after5 / out.before5 : 0;

  return (
    <div className="hedge">
      <div className="who" role="group" aria-label="Who is hedging">
        {WHO.map((w) => (
          <button key={w.id} type="button" aria-pressed={w === who} onClick={() => setWho(w)}>
            <b>{w.label}</b>
            <span>{w.when}</span>
          </button>
        ))}
      </div>
      <div className="controls wide">
        <label className="field">
          <span>Near</span>
          <select
            value={`${code}:${placeAt}`}
            onChange={(e) => {
              const [k, i] = e.target.value.split(":");
              setCode(k as typeof code);
              setPlaceAt(Number(i));
            }}
          >
            {(["RAINCHNNAI", "RAINMUMBAI"] as const).map((k) => (
              <optgroup key={k} label={`${snapshot.contracts[k].city} contract`}>
                {snapshot.contracts[k].places.map((p, i) => (
                  <option key={p.name} value={`${k}:${i}`}>
                    {p.name}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
        </label>
        <label className="slide">
          <span>
            Worst case loss <b>{rupees(lakh * 1e5)}</b>
          </span>
          <input type="range" min={5} max={200} step={5} value={lakh} onChange={(e) => setLakh(Number(e.target.value))} />
        </label>
        <label className="slide">
          <span>
            Price is <b>{premium === 0 ? "fair" : `${premium}% worse than fair`}</b>
          </span>
          <input type="range" min={0} max={15} value={premium} onChange={(e) => setPremium(Number(e.target.value))} />
        </label>
        <div className="seg" role="group" aria-label="Aim">
          <button type="button" aria-pressed={aim === "tail"} onClick={() => setAim("tail")}>
            Soften the worst years
          </button>
          <button type="button" aria-pressed={aim === "steady"} onClick={() => setAim("steady")}>
            Steady every year
          </button>
        </div>
      </div>

      <div className="answers">
        <div>
          <p className="label">The hedge</p>
          <p className="big">
            {out.lots === 0 ? "None" : `${out.lots > 0 ? "Buy" : "Sell"} ${num(Math.abs(out.lots))} lots`}
          </p>
          <p className="note">of the season&apos;s last contract, at {num(out.price)} mm</p>
        </div>
        <div>
          <p className="label">Average loss in the worst 5% of seasons</p>
          <p className="big">
            {rupees(out.before5)} <span className="to">to</span> {rupees(out.after5)}
          </p>
          <p className="note">
            {cut > 0.005
              ? `${Math.round(cut * 100)}% smaller`
              : "The hedge does not help here"}
          </p>
        </div>
      </div>

      <div ref={box} className="bars">
        <svg
          width={width}
          height={h}
          role="img"
          aria-label={`Loss in each of ${n} seasons, before and after the hedge`}
          onPointerMove={(e) => {
            const at = e.clientX - e.currentTarget.getBoundingClientRect().left;
            setHover(Math.max(0, Math.min(n - 1, Math.floor((at / width) * n))));
          }}
          onPointerLeave={() => setHover(null)}
        >
          {out.order.map((i, k) => {
            const w = Math.max(2, width / n - 2);
            const a = out.after[i];
            return (
              <g key={out.years[i]} opacity={hover === null || out.order[hover] === i ? 1 : 0.45}>
                <rect className="before" x={x(k)} width={w} y={y(out.loss[i])} height={Math.max(0, y(0) - y(out.loss[i]))} rx={1} />
                <rect className="after" x={x(k) + w * 0.22} width={w * 0.56} y={Math.min(y(a), y(0))} height={Math.max(1, Math.abs(y(a) - y(0)))} rx={1} />
              </g>
            );
          })}
          <text className="tick" x={width} y={18} textAnchor="end">
            Top of chart {rupees(top)}
          </text>
          <line className="zero" x1={0} x2={width} y1={y(0)} y2={y(0)} />
        </svg>
        <div className="key">
          <span>
            <i className="swatch before" /> Loss without a hedge
          </span>
          <span>
            <i className="swatch model" /> With it. Below the line is a gain
          </span>
          <span className="unit">
            {out.years[pick]}: {rupees(out.loss[pick])} became {rupees(out.after[pick])}
          </span>
        </div>
      </div>
    </div>
  );
}
