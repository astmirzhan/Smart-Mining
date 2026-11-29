// Cycle-time model in the browser: the same linear median regression as src/trip_linear.py.
// Coefficients come from data/demo.json, so forecasts match the Python pipeline exactly.

export function design(t, spec) {
  const dist = t.dist, grade = t.grade, pay = t.pay;
  const nominal = spec.nominal[t.model];
  const load = nominal ? pay / nominal : 1;
  const rough = t.surf !== "compacted_gravel" ? 1 : 0;
  const x = {
    distance_km: dist, grade_pct: grade, distance_x_grade: dist * grade,
    payload_t: pay, payload_x_grade: pay * grade, payload_x_distance: pay * dist,
    payload_x_distance_x_grade: pay * dist * grade,
    load_ratio: load, load_x_grade: load * grade, load_x_distance: load * dist,
    load_x_distance_x_grade: load * dist * grade,
    queue_load: t.ql, queue_unload: t.qu, queue_load_sq: t.ql ** 2, queue_unload_sq: t.qu ** 2,
    rough, rough_x_distance: rough * dist,
    shift_hour: t.sh, shift_edge: Math.min(t.sh, 11 - t.sh),
  };
  for (const w of spec.weathers) {
    const f = t.weather === w ? 1 : 0;
    x[`weather_${w}`] = f;
    x[`weather_${w}_x_distance`] = f * dist;
    x[`weather_${w}_x_rough`] = f * rough;
  }
  for (const m of spec.models.slice(1)) x[`model_${m}`] = t.model === m ? 1 : 0;
  return x;
}

/** Forecast in minutes plus per-group contributions relative to an average trip. */
export function forecast(t, model) {
  const x = design(t, model.spec);
  let total = model.intercept, base = model.intercept;
  const groups = {};
  model.features.forEach((name, i) => {
    const v = x[name] ?? 0;
    total += model.coef[i] * v;
    base += model.coef[i] * model.mean[i];
    const g = model.groups[i];
    if (g) groups[g] = (groups[g] ?? 0) + model.coef[i] * (v - model.mean[i]);
  });
  const factors = Object.entries(groups).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]));
  return { minutes: Math.max(total, model.min_minutes), raw: total, base, factors };
}
