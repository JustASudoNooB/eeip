import type { CompanyListItem, CompanyResponse } from "./types";

const API = import.meta.env.VITE_API ?? "http://localhost:8000";

async function get<T>(path: string): Promise<T> {
  const r = await fetch(`${API}${path}`);
  if (!r.ok) throw new Error(`${r.status}: ${(await r.json()).detail ?? r.statusText}`);
  return r.json();
}

export const fetchCompanies = () => get<CompanyListItem[]>("/companies");
export const fetchCompany = (ticker: string) => get<CompanyResponse>(`/company/${ticker}`);
