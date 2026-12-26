"use client";

import { useState } from "react";
import { dayOf, longDate, num, snapshot } from "@/lib/snapshot";
import { useWidth } from "./use-width";

/** The price of each month through the season. The range closes on the settlement. */
export function Months() {
  const c = snapshot.contracts.RAINCHNNAI;
  const [box, width] = useWidth<HTMLDivElement>(960);
  const [hover, setHover] = useState<number | null>(null);
  const across = width >= 720 ? 3 : 1;
  const w = Math.floor((width - (across - 1) * 24) / across);
  const h = across === 3 ? 260 : 190;
  const days = c.index.length;
  const lo = 400;
  const hi = 1700;
  const x = (i: number) => 38 + ((w - 46) * i) / days;
  const y = (v: number) => h - 26 - ((h - 38) * (v - lo)) / (hi - lo);

  return (
    <div ref={box} className="months" style={{ gridTemplateColumns: `repeat(${across}, 1fr)` }}>
      {c.months.map((m) => {
        const rows = m.by_day;
        const line = (k: number) => rows.map((r, i) => `${i ? "L" : "M"}${x(i)},${y(r[k])}`).join("");
        const band = `${line(3)}${rows.map((_, i) => `L${x(rows.length - 1 - i)},${y(rows[rows.length - 1 - i][2])}`).join("")}Z`;
        const at = hover === null ? null : Math.min(hover, rows.length - 1);
        const row = rows[at ?? 0];
        return (
          <figure key={m.name}>
            <figcaption>
              <b>{m.name}</b>
              <span>
                {at === null || at === 0 ? "Before the season" : longDate(dayOf(c, at - 1))}: worth {num(row[1])} mm,{" "}
                {row[3] - row[2] < 1 ? "settled" : `${num(row[2])} to ${num(row[3])}`}
              </span>
            </figcaption>
            <svg
              width={w}
              height={h}
              role="img"
              aria-label={`${m.name} contract: value and range on each day of the 2026 season`}
              onPointerMove={(e) => {
                const p = e.clientX - e.currentTarget.getBoundingClientRect().left;
                setHover(Math.max(0, Math.min(days, Math.round(((p - 38) / (w - 46)) * days))));
              }}
              onPointerLeave={() => setHover(null)}
            >
              {[500, 1000, 1500].map((v) => (
                <g key={v}>
                  <line className="grid" x1={38} x2={w - 8} y1={y(v)} y2={y(v)} />
                  <text className="tick" x={32} y={y(v) + 4} textAnchor="end">
                    {v}
                  </text>
                </g>
              ))}
              {[0, 30, 61, 91].map((i) => (
                <text key={i} className="tick" x={x(i)} y={h - 7}>
                  {dayOf(c, i).toLocaleDateString("en-IN", { month: "short", timeZone: "UTC" })}
                </text>
              ))}
              <path d={band} className="band" />
              <path d={line(1)} className="value" />
              {at !== null && <line className="cross" x1={x(at)} x2={x(at)} y1={10} y2={h - 26} />}
              <circle className="now" cx={x(at ?? rows.length - 1)} cy={y(rows[at ?? rows.length - 1][1])} r={4.5} />
            </svg>
          </figure>
        );
      })}
    </div>
  );
}
