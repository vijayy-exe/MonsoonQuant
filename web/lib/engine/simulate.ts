/**
 * The rainfall simulator, in the browser.
 *
 * A line for line port of core/src/simulate.cpp and core/include/mq/rng.hpp: same
 * Philox4x32-10 generator, same order of draws, same arithmetic. Given the same
 * seed it reproduces the C++ core season by season, and tests/unit/test_browser_engine.py
 * checks that it does.
 */

export type SimParams = {
  /** Chance of rain after a dry day, one per simulated day. */
  p01: number[];
  /** Chance of rain after a wet day. */
  p11: number[];
  /** Average rain on a wet day, mm. */
  meanAmt: number[];
  /** Normal rain for the day, mm. */
  lpa: number[];
  /** Gamma shape of wet day amounts. */
  shape: number;
  /** How much whole seasons differ from each other beyond chance. */
  overdispersion: number;
};

const M0 = 0xd2511f53;
const M1 = 0xcd9e8d57;
const W0 = 0x9e3779b9;
const W1 = 0xbb67ae85;
const TWO_PI = 6.283185307179586;
const SEASON_DAY = 0xffffffff;

const u = new Float64Array(4);

/** High 32 bits of a 32 x 32 bit product. */
function mulhi(a: number, b: number): number {
  const al = a & 0xffff;
  const ah = a >>> 16;
  const bl = b & 0xffff;
  const bh = b >>> 16;
  const mid = ah * bl + ((al * bl) >>> 16);
  const mid2 = al * bh + (mid & 0xffff);
  return (ah * bh + Math.floor(mid / 65536) + Math.floor(mid2 / 65536)) >>> 0;
}

/** Four uniforms in (0, 1), left in `u`. A pure function of its arguments. */
function draw(k0: number, k1: number, path: number, day: number, stream: number, attempt: number) {
  let x0 = path;
  let x1 = day;
  let x2 = stream;
  let x3 = attempt;
  for (let round = 0; round < 10; round++) {
    if (round > 0) {
      k0 = (k0 + W0) >>> 0;
      k1 = (k1 + W1) >>> 0;
    }
    const hi0 = mulhi(M0, x0);
    const lo0 = Math.imul(M0, x0) >>> 0;
    const hi1 = mulhi(M1, x2);
    const lo1 = Math.imul(M1, x2) >>> 0;
    const n0 = (hi1 ^ x1 ^ k0) >>> 0;
    const n2 = (hi0 ^ x3 ^ k1) >>> 0;
    x0 = n0;
    x1 = lo1;
    x2 = n2;
    x3 = lo0;
  }
  u[0] = (x0 + 0.5) / 4294967296;
  u[1] = (x1 + 0.5) / 4294967296;
  u[2] = (x2 + 0.5) / 4294967296;
  u[3] = (x3 + 0.5) / 4294967296;
}

const normal = (u1: number, u2: number) => Math.sqrt(-2 * Math.log(u1)) * Math.cos(TWO_PI * u2);

function gamma(k0: number, k1: number, path: number, day: number, shape: number, scale: number) {
  const boost = shape < 1;
  const d = (boost ? shape + 1 : shape) - 1 / 3;
  const c = 1 / Math.sqrt(9 * d);
  let sample = 0;
  for (let attempt = 0; ; attempt++) {
    draw(k0, k1, path, day, 1, attempt);
    const x = normal(u[0], u[1]);
    let v = 1 + c * x;
    if (v <= 0) continue;
    v = v * v * v;
    if (Math.log(u[2]) < 0.5 * x * x + d - d * v + d * Math.log(v)) {
      sample = d * v;
      break;
    }
  }
  if (boost) {
    draw(k0, k1, path, day, 2, 0);
    sample *= Math.pow(u[0], 1 / shape);
  }
  return sample * scale;
}

/** One season. Writes the day's rain into `rain` and returns the season total. */
export function simulateSeason(
  p: SimParams,
  seed: number,
  path: number,
  startWet: boolean,
  rain: Float64Array,
): number {
  const k0 = Math.floor(seed / 4294967296) >>> 0;
  const k1 = seed >>> 0;
  let season = 1;
  if (p.overdispersion > 0) {
    draw(k0, k1, path, SEASON_DAY, 3, 0);
    const s = p.overdispersion;
    season = Math.exp(-0.5 * s * s + s * normal(u[0], u[1]));
  }
  let wet = startWet;
  let total = 0;
  for (let t = 0; t < p.p01.length; t++) {
    draw(k0, k1, path, t, 0, 0);
    wet = u[0] < (wet ? p.p11[t] : p.p01[t]);
    const amount = wet ? gamma(k0, k1, path, t, p.shape, (p.meanAmt[t] * season) / p.shape) : 0;
    rain[t] = amount;
    total += amount;
  }
  return total;
}

/** Season totals for paths 0 to n - 1. */
export function simulateTotals(p: SimParams, seed: number, n: number, startWet = false) {
  const rain = new Float64Array(p.p01.length);
  const out = new Float64Array(n);
  for (let i = 0; i < n; i++) out[i] = simulateSeason(p, seed, i, startWet, rain);
  return out;
}
