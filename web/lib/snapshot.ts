import type { SimParams } from "./engine/simulate";
import data from "./snapshot.json";

export type Month = {
  name: string;
  settles_on: string;
  settled: boolean;
  /** One row per day, starting the day before the season: index, value, 5%, 95%. */
  by_day: number[][];
  past: number[];
};

export type Contract = {
  code: string;
  city: string;
  season: [string, string];
  seen_to: string;
  anchor: number;
  multiplier: number;
  stations: { name: string; lat: number; lon: number }[];
  years: number[];
  index: number[];
  band: Record<"5" | "25" | "50" | "75" | "95", number[]>;
  past_final: number[];
  past_rain: number[];
  months: Month[];
  sim: SimParams & { check: { real: number[]; simulated: number[] } };
  basis: number[][];
  places: { name: string; lat: number; lon: number; season_mm: (number | null)[] }[];
};

export type ContestModel = {
  id: string;
  crps: number;
  skill: number | null;
  skill_90: number[] | null;
  coverage_90: number;
};

export type LedgerRow = {
  text: string;
  payload_sha256: string;
  prev_hash: string;
  row_hash: string;
  id: number;
  model: string;
  version: string;
  issued: string;
  from: string;
  q: Record<string, number>;
  fallen_since: number;
};

export type Snapshot = {
  as_of: string;
  contracts: Record<"RAINCHNNAI" | "RAINMUMBAI", Contract>;
  contest: { test_seasons: number; min_train_seasons: number; forecasts: number; models: ContestModel[] };
  ledger: { rows: LedgerRow[] };
};

export const snapshot = data as unknown as Snapshot;

const DAY = 86_400_000;

export function dayOf(c: Contract, i: number): Date {
  return new Date(Date.parse(c.season[0]) + i * DAY);
}

export function dayIndex(c: Contract, iso: string): number {
  return Math.round((Date.parse(iso) - Date.parse(c.season[0])) / DAY);
}

const short = new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", timeZone: "UTC" });
const long = new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "long", timeZone: "UTC" });
export const shortDate = (d: Date) => short.format(d);
export const longDate = (d: Date) => long.format(d);

export const num = (x: number) => Math.round(x).toLocaleString("en-IN");

/** Rupees the way they are said in India. */
export function rupees(x: number): string {
  const a = Math.abs(x);
  const sign = x < 0 ? "−" : "";
  if (a >= 1e7) return `${sign}₹${(a / 1e7).toFixed(2)} crore`;
  if (a >= 1e5) return `${sign}₹${(a / 1e5).toFixed(1)} lakh`;
  return `${sign}₹${Math.round(a).toLocaleString("en-IN")}`;
}
