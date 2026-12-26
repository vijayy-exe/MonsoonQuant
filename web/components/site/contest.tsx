import { snapshot } from "@/lib/snapshot";

const NAMES: Record<string, [string, string]> = {
  clim_baseline: ["The plain average", "every earlier season counts the same"],
  soft_enso_iod_v1: ["Ocean-weighted average", "seasons with similar oceans count for more"],
  enso_clim_v1: ["El Niño sorting", "only seasons in the same El Niño state"],
  analog_v1: ["Five closest seasons", "the most similar years on record"],
  lgbm_q_v1: ["Machine learning", "boosted trees on four signals"],
  lgbm_q_cqr_v1: ["Machine learning, recalibrated", "the same with corrected ranges"],
};
const LO = -0.28;
const HI = 0.04;
const at = (v: number) => `${((v - LO) / (HI - LO)) * 100}%`;

export function Contest() {
  const models = [...snapshot.contest.models].sort((a, b) => a.crps - b.crps);
  return (
    <div className="contest" role="table" aria-label="Forecast models compared with the plain average">
      {models.map((m) => (
        <div role="row" key={m.id}>
          <div role="cell">
            <b>{NAMES[m.id][0]}</b>
            <span>{NAMES[m.id][1]}</span>
          </div>
          <div role="cell" className="track">
            <i className="par" style={{ left: at(0) }} />
            {m.skill_90 && (
              <i className="range" style={{ left: at(m.skill_90[0]), width: `${((m.skill_90[1] - m.skill_90[0]) / (HI - LO)) * 100}%` }} />
            )}
            <i className={m.skill === null ? "dot par-dot" : "dot"} style={{ left: at(m.skill ?? 0) }} />
          </div>
          <div role="cell" className="score">
            {m.skill === null ? "Best" : `${Math.abs(m.skill * 100).toFixed(0)}% worse`}
          </div>
        </div>
      ))}
    </div>
  );
}
