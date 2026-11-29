// Checks that app/web/model.js reproduces the Python cycle-time forecasts.
import { readFileSync } from "node:fs";
import { forecast } from "../app/web/model.js";
const d = JSON.parse(readFileSync(new URL("../app/web/data/demo.json", import.meta.url)));
let worst = 0;
for (const t of d.trips) worst = Math.max(worst, Math.abs(forecast(t, d.trip_model).minutes - t.py));
const f = forecast(d.trips[0], d.trip_model);
const sum = f.base + f.factors.reduce((s, [, v]) => s + v, 0);
console.log(`trips: ${d.trips.length}, max |js - python| = ${worst.toExponential(2)} min`);
console.log(`first trip ${f.minutes.toFixed(2)} min, base ${f.base.toFixed(2)} + factors = ${sum.toFixed(2)}`);
if (worst > 1e-3) process.exit(1);
