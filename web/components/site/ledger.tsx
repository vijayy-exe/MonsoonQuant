"use client";

import { useState } from "react";
import { type LedgerRow, num, shortDate, snapshot } from "@/lib/snapshot";

const NAMES: Record<string, string> = {
  clim_v1: "Plain average",
  enso_clim_v1: "El Niño sorting",
  analog_v1: "Five closest seasons",
  lgbm_q_v1: "Machine learning",
  lgbm_q_cqr_v1: "Machine learning, recalibrated",
};

async function sha256(text: string): Promise<string> {
  const bytes = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(bytes)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

/** Recomputes the chain. Returns the row where it first breaks, or null. */
async function check(rows: LedgerRow[]): Promise<number | null> {
  let prev = "0".repeat(64);
  for (let i = 0; i < rows.length; i++) {
    const r = rows[i];
    const payload = await sha256(r.text);
    const row = await sha256(prev + payload);
    if (payload !== r.payload_sha256 || r.prev_hash !== prev || row !== r.row_hash) return i;
    prev = row;
  }
  return null;
}

/** What someone would do to make a bad forecast look good: nudge its median. */
function forge(r: LedgerRow): LedgerRow {
  return { ...r, text: r.text.replace(/"0\.5":[\d.]+/, `"0.5":${r.fallen_since}`) };
}

/** Rows committed to the public repository in October 2026. */
const PUBLIC = 4;
const MAX = 2600;
const at = (v: number) => `${(Math.min(v, MAX) / MAX) * 100}%`;

export function Ledger() {
  const { rows } = snapshot.ledger;
  const [state, setState] = useState<{ ok: boolean; text: string; row: number | null } | null>(null);

  async function run(tamper: boolean) {
    const target = 3; // one of the four that have been public since October
    const list = tamper ? rows.map((r, i) => (i === target ? forge(r) : r)) : rows;
    const broken = await check(list);
    setState(
      broken === null
        ? { ok: true, row: null, text: `All ${rows.length} forecasts are exactly as published.` }
        : {
            ok: false,
            row: broken,
            text: `Caught. Forecast ${broken + 1} was changed to match the real rain, and its seal no longer fits.`,
          },
    );
  }

  return (
    <div className="ledger">
      <div className="rows" role="table" aria-label="Sealed forecasts and the rain that followed">
        {rows.map((r, i) => {
          const single = r.q["0.05"] === r.q["0.95"];
          return (
            <div role="row" key={r.id} className={state?.row === i ? "broken" : ""}>
              <div role="cell">
                <b>{NAMES[r.model]}</b>
                <span>
                  {single ? "One season of data, kept as a mistake" : `Forecast from ${shortDate(new Date(r.from))}`}
                  {i < PUBLIC ? ", public since October" : ""}
                </span>
              </div>
              <div role="cell" className="track">
                <i className="range" style={{ left: at(r.q["0.05"]), width: `calc(${at(r.q["0.95"])} - ${at(r.q["0.05"])})` }} />
                <i className="dot" style={{ left: at(r.q["0.5"]) }} />
                <i className="truth" style={{ left: at(r.fallen_since) }} />
              </div>
              <div role="cell" className="score">
                {num(r.q["0.5"])} mm
              </div>
              <code role="cell">{r.row_hash.slice(0, 8)}</code>
            </div>
          );
        })}
      </div>
      <div className="key">
        <span>
          <i className="swatch model" /> Forecast and its 90% range
        </span>
        <span>
          <i className="swatch truth" /> Rain since, {num(rows[rows.length - 1].fallen_since)} mm by{" "}
          {shortDate(new Date(snapshot.as_of))}
        </span>
      </div>
      <div className="actions">
        <button type="button" className="primary" onClick={() => void run(false)}>
          Check the seals
        </button>
        <button type="button" className="plain" onClick={() => void run(true)}>
          Try to cheat
        </button>
        <p className={`outcome ${state && !state.ok ? "bad" : ""}`} role="status">
          {state?.text}
        </p>
      </div>
    </div>
  );
}
