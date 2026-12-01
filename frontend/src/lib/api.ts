export type Lang = "ru" | "kz";

export interface Meta {
  classes: string[];
  i18n: { causes: Record<string, Record<Lang, string>>; values: [string, Record<Lang, string>][] };
  metrics: { f1: number; f1_base: number; mae: number; mae_base: number; per_class: Record<string, number> };
  shifts: string[];
  review_conf: number;
  long_stop_min: number;
  fuel_rate: number;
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
  fuel: { engine_hours: number; liters: number; rate: number; by_cause: { cause: string; hours: number; liters: number }[] };
  by_hour: { h: number; queue_load: number; stops: number }[];
  peak_hour: number; peak_text: Text;
  review: { threshold: number; count: number; share: number; done: number; fixed: number; ids: string[] };
  compare: { shifts: { shift: string; idle_hours: number; liters: number }[]; avg_idle_hours: number; delta: number; rank: number; n: number; text: Text };
}

export interface Label { cause: string; model_cause: string; verdict: "ok" | "fixed"; at: string }

export interface Forecast { minutes: number; base: number; factors: [string, number][]; lo: number; hi: number; coverage: number }

async function get<T>(url: string, init?: RequestInit): Promise<T> {
  const r = await fetch(url, init);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r.json() as Promise<T>;
}

export const api = {
  meta: () => get<Meta>("/api/meta"),
  stops: (shift: string) => get<Stop[]>(`/api/stops?shift=${encodeURIComponent(shift)}`),
  insights: (shift: string, rate: number) =>
    get<Insights>(`/api/insights?shift=${encodeURIComponent(shift)}&rate=${rate}`),
  trips: () => get<Trip[]>("/api/trips?limit=200"),
  labels: (shift: string) => get<Record<string, Label>>(`/api/feedback?shift=${encodeURIComponent(shift)}`),
  label: (id: string, cause: string) =>
    get<Label>("/api/feedback", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ id, cause }) }),
  unlabel: (id: string) => get<{ ok: boolean }>(`/api/feedback/${encodeURIComponent(id)}`, { method: "DELETE" }),
  forecast: (t: Trip) =>
    get<Forecast>("/api/forecast", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(t) }),
};
