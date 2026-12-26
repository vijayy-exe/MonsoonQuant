"use client";

import { useState } from "react";
import { num, snapshot } from "@/lib/snapshot";
import { useWidth } from "./use-width";

const COASTAL = new Set(["Chennai", "Nellore", "Puducherry", "Mumbai", "Alibag", "Ratnagiri coast"]);
const SEA = 116; // room for the coastal names, over the water

/** How far from the gauges the contract is any use. The map cells are IMD's own, and
 * they exist over land only, so the coast draws itself. */
export function Reach() {
  const [code, setCode] = useState<"RAINCHNNAI" | "RAINMUMBAI">("RAINCHNNAI");
  const [hover, setHover] = useState<number | null>(null);
  const c = snapshot.contracts[code];
  const [box, width] = useWidth<HTMLDivElement>(560);
  const lats = c.basis.map((b) => b[0]);
  const lons = c.basis.map((b) => b[1]);
  const [la0, la1] = [Math.min(...lats) - 0.125, Math.max(...lats) + 0.125];
  const [lo0, lo1] = [Math.min(...lons) - 0.125, Math.max(...lons) + 0.125];
  const west = code === "RAINMUMBAI";
  const k = Math.min((width - SEA) / (lo1 - lo0), 520 / (la1 - la0));
  const x = (lon: number) => (lon - lo0) * k + (west ? SEA : 0);
  /** Coastal names go over the sea and the rest over the land. */
  const left = (name: string) => COASTAL.has(name) === west;
  const y = (lat: number) => (la1 - lat) * k;
  const at = hover === null ? null : c.basis[hover];
  const step = (v: number) => Math.min(4, Math.floor(v * 5));
  const table = c.places.map((p) => {
    const cell = c.basis.reduce((a, b) =>
      (a[0] - p.lat) ** 2 + (a[1] - p.lon) ** 2 <= (b[0] - p.lat) ** 2 + (b[1] - p.lon) ** 2 ? a : b,
    );
    return { ...p, share: cell[3] };
  });

  return (
    <div className="reach">
      <div>
        <div className="seg" role="group" aria-label="City">
          {(["RAINCHNNAI", "RAINMUMBAI"] as const).map((id) => (
            <button
              key={id}
              type="button"
              aria-pressed={id === code}
              onClick={() => {
                setCode(id);
                setHover(null);
              }}
            >
              {snapshot.contracts[id].city}
            </button>
          ))}
        </div>
        <table>
          <thead>
            <tr>
              <th>Place</th>
              <th>Rain risk covered</th>
            </tr>
          </thead>
          <tbody>
            {table.map((p) => (
              <tr key={p.name}>
                <td>{p.name}</td>
                <td>{Math.round(p.share * 100)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="note" aria-live="polite">
          {at
            ? `${at[0].toFixed(2)}°N ${at[1].toFixed(2)}°E: ${Math.round(at[3] * 100)}% covered, normal season ${num(at[4])} mm`
            : "Point at a square to read it."}
        </p>
        {west && (
          <p className="note">
            Both Mumbai gauges fall inside one square of the rain grid, so Mumbai&apos;s own 100% is guaranteed, not earned.
          </p>
        )}
      </div>
      <div ref={box}>
        <svg
          width={(lo1 - lo0) * k + SEA}
          height={(la1 - la0) * k}
          role="img"
          aria-label={`Share of season rainfall risk the ${c.city} contract covers, by location`}
          onPointerLeave={() => setHover(null)}
        >
          {c.basis.map((b, i) => (
            <rect
              key={`${b[0]},${b[1]}`}
              className={`cell s${step(b[3])}`}
              x={x(b[1] - 0.125) + 1}
              y={y(b[0] + 0.125) + 1}
              width={0.25 * k - 2}
              height={0.25 * k - 2}
              rx={3}
              onPointerEnter={() => setHover(i)}
            />
          ))}
          {c.places.map((p) => (
            <g key={p.name} className="place">
              <circle cx={x(p.lon)} cy={y(p.lat)} r={4} />
              <text
                x={x(p.lon) + (left(p.name) ? -8 : 8)}
                y={y(p.lat) + 4}
                textAnchor={left(p.name) ? "end" : "start"}
              >
                {p.name}
              </text>
            </g>
          ))}
        </svg>
        <div className="key">
          {["0 to 20%", "20 to 40%", "40 to 60%", "60 to 80%", "Over 80%"].map((t, i) => (
            <span key={t}>
              <i className={`swatch cell s${i}`} /> {t}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
