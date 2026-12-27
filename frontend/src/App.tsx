import { useEffect, useState } from "react";
import { fetchCompanies, fetchCompany } from "./api";
import MetricCard from "./components/MetricCard";
import type { CompanyListItem, CompanyResponse } from "./types";

const ENGINE_TITLES: Record<string, string> = {
  research_priority: "Research Priority",
  thesis: "Investment Thesis",
  company: "Company Intelligence",
  financial: "Financial Intelligence",
  valuation: "Valuation Intelligence",
  business_quality: "Business Quality",
  industry: "Industry Intelligence",
};

export default function App() {
  const [companies, setCompanies] = useState<CompanyListItem[]>([]);
  const [ticker, setTicker] = useState<string>("");
  const [data, setData] = useState<CompanyResponse | null>(null);
  const [error, setError] = useState<string>("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchCompanies()
      .then((cs) => { setCompanies(cs); if (cs.length) setTicker(cs[0].ticker); })
      .catch((e) => setError(`Backend unreachable — start the API first. ${e.message}`));
  }, []);

  useEffect(() => {
    if (!ticker) return;
    setLoading(true); setError("");
    fetchCompany(ticker)
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [ticker]);

  return (
    <div className="shell">
      <header className="masthead">
        <div>
          <span className="wordmark">EEIP</span>
          <span className="tagline">Explainable Equity Intelligence · NIFTY 500</span>
        </div>
        <label className="picker">
          Company
          <select value={ticker} onChange={(e) => setTicker(e.target.value)}>
            {companies.map((c) => (
              <option key={c.ticker} value={c.ticker}>{c.name} · {c.sector}</option>
            ))}
          </select>
        </label>
      </header>

      {error && <p className="notice">{error}</p>}
      {loading && <p className="notice">Loading analysis…</p>}

      {data && !loading && (
        <main>
          <section className="identity">
            <h1>{data.name}</h1>
            <div className="badges">
              <span className="badge">{data.sector}</span>
              {data.is_financial && <span className="badge">Financial-sector rules</span>}
              <span className="badge">Statements as of {data.as_of}</span>
              <span className={`badge ${data.quarters_stale > 2 ? "badge-warn" : ""}`}>
                {data.quarters_stale} quarter{data.quarters_stale === 1 ? "" : "s"} old
              </span>
              <span className="badge">source: {data.source}</span>
            </div>
          </section>

          {data.engines.map((block) => (
            <section key={block.engine} className="engine">
              <h2>{ENGINE_TITLES[block.engine] ?? block.engine}</h2>
              <div className={`grid grid-${block.engine}`}>
                {block.results.map((m) => <MetricCard key={m.key} m={m} />)}
              </div>
            </section>
          ))}

          <footer className="foot">
            Research and education only — EEIP explains, it does not advise.
            Every reading shows its context, limitations and evidence source.
          </footer>
        </main>
      )}
    </div>
  );
}
