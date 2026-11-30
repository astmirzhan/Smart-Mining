export type Lang = "ru" | "kz";

export interface Meta {
  classes: string[];
  i18n: { causes: Record<string, Record<Lang, string>>; values: [string, Record<Lang, string>][] };
  metrics: { f1: number; f1_base: number; mae: number; mae_base: number; per_class: Record<string, number> };
  shifts: string[];
  trip_options: { models: string[]; weathers: string[]; surfaces: string[] };
}

export interface Stop {
  id: string; t: string; shift: string; h: number; truck: string; loc: string; weather: string;
  dur: number; eng: number; q: number; spd: number; blast: number; cause: string; conf: number;
  why: Record<Lang, [string, number][]>;
}

export interface Trip {
  id?: string; truck?: string; model: string; pay: number; dist: number; grade: number;
  surf: string; weather: string; ql: number; qu: number; sh: number;
}

type Text = Record<Lang, string>;
export interface Action {
  key: string; kind: "saving" | "loss"; hours: number; title: Text; detail: Text;
  per_trip?: number; trips_gain?: number;
}
export interface Insights {
  headline: Text; idle_hours: number; stops: number; trucks: number; trips_est: number; cycle: number;
  by_cause: { cause: string; hours: number; share: number }[];
  top_trucks: { truck: string; hours: number }[];
  levers: Action[]; losses: Action[];
}

export interface Forecast { minutes: number; base: number; factors: [string, number][] }

async function get<T>(url: string, init?: RequestInit): Promise<T> {
  const r = await fetch(url, init);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r.json() as Promise<T>;
}

export const api = {
  meta: () => get<Meta>("/api/meta"),
  stops: (shift: string) => get<Stop[]>(`/api/stops?shift=${encodeURIComponent(shift)}`),
  insights: (shift: string) => get<Insights>(`/api/insights?shift=${encodeURIComponent(shift)}`),
  trips: () => get<Trip[]>("/api/trips?limit=200"),
  forecast: (t: Trip) =>
    get<Forecast>("/api/forecast", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(t) }),
};
