import type { MetricResult } from "../types";

const VERDICT_LABEL: Record<string, string> = {
  strong_positive: "Strong", positive: "Positive", neutral: "Neutral",
  caution: "Caution", negative: "Negative", insufficient_data: "No data",
};

function fmt(v: number | string | null): string {
  if (v === null) return "—";
  if (typeof v === "string") return v;
  return v.toLocaleString("en-IN", { maximumFractionDigits: 2 });
}

/** Four-Questions mapping (constitution §1.2):
 * value+verdict = what's happening · interpretation = why · why_it_matters = why care
 * caveats = what to keep in mind / monitor next. The verdict spine is the signature:
 * every number is physically attached to its judgment; missing data is a dashed spine. */
export default function MetricCard({ m }: { m: MetricResult }) {
  return (
    <article className={`card v-${m.verdict}`}>
      <header className="card-head">
        <h3>{m.label}</h3>
        <span className={`stamp v-${m.verdict}`}>{VERDICT_LABEL[m.verdict]}</span>
      </header>
      <div className="value-line">
        <span className="value">{fmt(m.value)}</span>
        {m.value !== null && m.unit && <span className="unit">{m.unit}</span>}
      </div>
      <p className="interp">{m.interpretation}</p>
      <details>
        <summary>Why it matters &amp; caveats</summary>
        <p><strong>Why it matters.</strong> {m.why_it_matters}</p>
        <p><strong>Keep in mind.</strong> {m.caveats}</p>
      </details>
    </article>
  );
}
