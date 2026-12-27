export type Verdict =
  | "strong_positive" | "positive" | "neutral"
  | "caution" | "negative" | "insufficient_data";

export interface MetricResult {
  key: string;
  label: string;
  value: number | string | null;
  unit: string;
  interpretation: string;
  why_it_matters: string;
  caveats: string;
  verdict: Verdict;
  data_tier: number;
  as_of: string;
  source: string;
  context: { sector_avg: number | null; company_hist_avg: number | null; percentile: number | null };
}

export interface EngineBlock { engine: string; results: MetricResult[] }

export interface CompanyResponse {
  ticker: string; name: string; sector: string; is_financial: boolean;
  as_of: string; source: string; quarters_stale: number;
  engines: EngineBlock[];
}

export interface CompanyListItem { ticker: string; name: string; sector: string; is_financial: boolean }
