// Smart Mining dispatcher demo. Data: data/demo.json (built by `make demo` from the trained models).
import { forecast } from "./model.js";

const COLORS = {
  queue_load: "#9B7BF2", queue_unload: "#6E9BF0", excavator_move: "#C2A6F7", breakdown: "#EE6E5E",
  refuel: "#F4BE5C", shift_change: "#A3A9B5", weather: "#56BCCB", blasting: "#F2914A", no_reason: "#CDD0D7",
};

const UI = {
  stops: ["Остановки", "Тоқтаулар"], trips: ["Рейсы", "Рейстер"], shift: ["Сводка смены", "Ауысым қорытындысы"],
  dispatcher: ["Диспетчер", "Диспетчер"], shiftLabel: ["Смена", "Ауысым"], min: ["мин", "мин"],
  why: ["Почему так", "Неліктен"], quality: ["Качество модели", "Модель сапасы"],
  confidence: ["Уверенность", "Сенімділік"], idle: ["мин простоя за смену", "ауысымдағы тоқтау, мин"],
  hours: ["Простой по часам", "Сағаттар бойынша тоқтау"], peak: ["Пик", "Шың"],
  causes: ["Причины простоя", "Тоқтау себептері"], all: ["Все", "Барлығы"],
  colId: ["ID", "ID"], colTime: ["Время", "Уақыт"], colTruck: ["Самосвал", "Самосвал"], colPlace: ["Место", "Орын"],
  colMin: ["Мин", "Мин"], colCause: ["Причина", "Себебі"], colConf: ["Уверенность", "Сенімділік"],
  params: ["Параметры рейса", "Рейс параметрлері"], fromList: ["Из списка", "Тізімнен"], whatIf: ["Что если", "Егер де"],
  payload: ["Груз, т", "Жүк, т"], distance: ["Расстояние, км", "Қашықтық, км"], grade: ["Уклон, %", "Еңіс, %"],
  ql: ["Очередь на погрузке", "Тиеудегі кезек"], qu: ["Очередь на разгрузке", "Түсірудегі кезек"],
  sh: ["Час смены", "Ауысым сағаты"], surface: ["Покрытие", "Жол жабыны"], weather: ["Погода", "Ауа райы"],
  model: ["Модель", "Модель"], forecast: ["Прогноз цикла", "Цикл болжамы"], typical: ["Обычный рейс", "Әдеттегі рейс"],
  vsTypical: ["к обычному рейсу", "әдеттегі рейсқа"], factors: ["Что влияет, мин", "Не әсер етеді, мин"],
  build: ["Из чего складывается прогноз", "Болжам неден құралады"], other: ["прочее", "басқа"],
  total: ["Всего простоя, мин", "Барлық тоқтау, мин"], count: ["Остановок", "Тоқтаулар саны"],
  main: ["Главная причина", "Басты себеп"], trucksLoss: ["Самосвалы с наибольшими потерями", "Ең көп уақыт жоғалтқан самосвалдар"],
  engineOn: ["двигатель работал", "қозғалтқыш қосулы"], engineOff: ["двигатель заглушен", "қозғалтқыш сөндірулі"],
  queueAhead: ["впереди в очереди", "алда кезекте"], speed: ["скорость", "жылдамдық"], kmh: ["км/ч", "км/сағ"],
  stopsWord: ["остановок", "тоқтау"], noData: ["Нет данных. Запустите make demo.", "Деректер жоқ. make demo іске қосыңыз."],
};

const params = new URLSearchParams(location.search);
const S = {
  lang: params.get("lang") === "kz" ? "kz" : "ru",
  view: ["stops", "trips", "shift"].includes(params.get("tab")) ? params.get("tab") : "stops",
  shift: null, stopId: null, cause: "all", truck: null,
  tripMode: "list", tripId: null, wi: null,
};
let D = null;
let uid = 0;

const L = () => (S.lang === "kz" ? 1 : 0);
const t = (key) => UI[key][L()];
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const fmt = (n, d = 0) => Number(n).toLocaleString("ru-RU", { maximumFractionDigits: d, minimumFractionDigits: d });
const cause = (c) => D.i18n.causes[c]?.[S.lang] ?? c;
const value = (raw) => {
  const low = String(raw).toLowerCase();
  for (const [token, names] of D.i18n.values) if (low.includes(token)) return names[S.lang];
  return String(raw);
};
const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const soft = (hex, a = 0.2) => {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`;
};
const pill = (c) => `<span class="pill" style="background:${soft(COLORS[c], 0.22)}">${esc(cause(c))}</span>`;

// ------------------------------------------------------------------ icons and illustration

const ICON = {
  stops: '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/></svg>',
  trips: '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 16V8h10l3 4h5v4"/><circle cx="7" cy="17" r="2"/><circle cx="17" cy="17" r="2"/></svg>',
  shift: '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 19h16"/><path d="M5 15l4-5 4 3 6-7"/></svg>',
  clock: '<svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="#16181D" stroke-width="1.6"><circle cx="12" cy="13" r="8"/><path d="M12 9v4l3 2M9 2h6"/></svg>',
  pick: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#16181D" stroke-width="1.7" stroke-linecap="round"><path d="M14 4c3 .5 5.5 3 6 6"/><path d="M14 4c-3.5-.6-7 .4-9 2.4"/><path d="M13 7L4 20"/></svg>',
};

const LOGO = `<svg width="38" height="38" viewBox="0 0 38 38"><rect x="3" y="3" width="32" height="32" rx="11" fill="none" stroke="#16181D" stroke-width="4.5"/><path d="M12 25 L19 13 L26 25 Z" fill="#9B7BF2"/></svg>`;

function wheel(cx, id) {
  let bolts = "";
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2;
    bolts += `<circle cx="${(cx + 19 * Math.cos(a)).toFixed(1)}" cy="${(322 + 19 * Math.sin(a)).toFixed(1)}" r="3.2" fill="#8F95A0"/>`;
  }
  return `<circle cx="${cx}" cy="322" r="70" fill="#25282F"/>
    <circle cx="${cx}" cy="322" r="62" fill="none" stroke="#33373F" stroke-width="7" stroke-dasharray="9 7"/>
    <circle cx="${cx}" cy="322" r="42" fill="url(#rim${id})"/><circle cx="${cx}" cy="322" r="30" fill="#C6CAD2"/>
    <circle cx="${cx}" cy="322" r="12" fill="#9096A1"/>${bolts}`;
}

/** Rigid haul truck, side view. The ore in the bed takes the colour of the stop cause. */
function truckSVG(ore, cls = "truck") {
  const id = ++uid;
  return `<svg class="${cls}" viewBox="0 0 760 420" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="haul truck">
  <defs>
    <linearGradient id="body${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#E1E3E9"/></linearGradient>
    <linearGradient id="glass${id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#626A7A"/><stop offset="1" stop-color="#2A2F38"/></linearGradient>
    <linearGradient id="ore${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${ore}"/><stop offset="1" stop-color="${ore}" stop-opacity=".7"/></linearGradient>
    <radialGradient id="rim${id}"><stop offset=".6" stop-color="#E4E6EB"/><stop offset="1" stop-color="#C9CDD4"/></radialGradient>
    <clipPath id="bed${id}"><path d="M250 96 L700 70 Q712 70 710 84 L690 246 L300 246 L272 122 L250 116 Z"/></clipPath>
  </defs>
  <rect x="236" y="54" width="11" height="68" rx="5" fill="#A6ACB6"/>
  <path d="M276 99 Q318 54 372 82 Q420 36 484 74 Q544 30 604 66 Q652 44 700 70 L250 96 Z" fill="url(#ore${id})"/>
  <g clip-path="url(#bed${id})">
    <path d="M250 96 L700 70 L712 84 L690 246 L300 246 L272 122 Z" fill="url(#body${id})"/>
    <g stroke="#D8DBE2" stroke-width="8"><line x1="360" y1="60" x2="360" y2="250"/><line x1="440" y1="60" x2="440" y2="250"/><line x1="520" y1="60" x2="520" y2="250"/><line x1="600" y1="60" x2="600" y2="250"/></g>
    <rect x="250" y="214" width="470" height="34" fill="rgba(22,24,29,.04)"/>
  </g>
  <path d="M250 96 L700 70 Q712 70 710 84 L690 246 L300 246 L272 122 L250 116 Z" fill="none" stroke="#D3D7DE"/>
  <path d="M106 104 L252 96 L252 116 L106 119 Z" fill="url(#body${id})" stroke="#D3D7DE"/>
  <rect x="120" y="248" width="540" height="34" rx="9" fill="#C8CCD4"/>
  <rect x="92" y="190" width="176" height="66" rx="12" fill="url(#body${id})" stroke="#D3D7DE"/>
  <rect x="120" y="118" width="120" height="92" rx="12" fill="url(#body${id})" stroke="#D3D7DE"/>
  <rect x="136" y="130" width="74" height="50" rx="7" fill="url(#glass${id})"/>
  <path d="M146 136 L170 136 L150 172 L140 172 Z" fill="rgba(255,255,255,.2)"/>
  <line x1="222" y1="134" x2="222" y2="200" stroke="#D3D7DE" stroke-width="3"/>
  <line x1="120" y1="150" x2="96" y2="160" stroke="#A6ACB6" stroke-width="4"/><rect x="86" y="154" width="12" height="22" rx="3" fill="#A6ACB6"/>
  <rect x="68" y="232" width="44" height="44" rx="8" fill="#BDC2CA"/><rect x="74" y="212" width="18" height="11" rx="3" fill="#F4BE5C"/>
  <g stroke="#B5BAC3" stroke-width="4"><line x1="104" y1="262" x2="104" y2="322"/><line x1="124" y1="262" x2="124" y2="322"/><line x1="104" y1="280" x2="124" y2="280"/><line x1="104" y1="298" x2="124" y2="298"/><line x1="104" y1="316" x2="124" y2="316"/></g>
  <path d="M112 270 A82 82 0 0 1 272 270" fill="none" stroke="#C8CCD4" stroke-width="12" stroke-linecap="round"/>
  <path d="M478 270 A82 82 0 0 1 642 270" fill="none" stroke="#C8CCD4" stroke-width="12" stroke-linecap="round"/>
  ${wheel(192, id)}${wheel(560, id)}
  <circle cx="676" cy="252" r="9" fill="#A6ACB6"/>
</svg>`;
}

function gauge(v) {
  const len = Math.PI * 80;
  return `<svg viewBox="0 0 200 120"><defs><linearGradient id="gg" x1="0" x2="1"><stop offset="0" stop-color="#F7D58E"/><stop offset="1" stop-color="#F2AE3E"/></linearGradient></defs>
    <path d="M20 106 A80 80 0 0 1 180 106" fill="none" stroke="#F3F3F6" stroke-width="15" stroke-linecap="round"/>
    <path d="M20 106 A80 80 0 0 1 180 106" fill="none" stroke="url(#gg)" stroke-width="15" stroke-linecap="round" stroke-dasharray="${(v * len).toFixed(1)} ${len.toFixed(1)}"/>
    <text x="100" y="100" text-anchor="middle" font-size="36" font-weight="500" fill="#16181D" letter-spacing="-1.5">${Math.round(v * 100)}%</text></svg>`;
}

/** Smooth area chart of idle minutes per hour of the shift. */
function hoursChart(values, mark) {
  const W = 460, H = 170, pad = 14, top = 18;
  const max = Math.max(...values, 1);
  const pts = values.map((v, i) => [pad + (i * (W - 2 * pad)) / (values.length - 1), top + (1 - v / max) * (H - top - 26)]);
  let d = `M${pts[0][0]},${pts[0][1]}`;
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[i - 1] || pts[i], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] || p2;
    d += ` C${p1[0] + (p2[0] - p0[0]) / 6},${p1[1] + (p2[1] - p0[1]) / 6} ${p2[0] - (p3[0] - p1[0]) / 6},${p2[1] - (p3[1] - p1[1]) / 6} ${p2[0]},${p2[1]}`;
  }
  const area = `${d} L${pts.at(-1)[0]},${H - 26} L${pts[0][0]},${H - 26} Z`;
  const peak = values.indexOf(max);
  const markers = [...new Set([peak, mark])].filter((i) => i != null && i >= 0).map((i) =>
    `<line x1="${pts[i][0]}" y1="${pts[i][1]}" x2="${pts[i][0]}" y2="${H - 26}" stroke="#9B7BF2" stroke-dasharray="4 4"/>
     <circle cx="${pts[i][0]}" cy="${pts[i][1]}" r="6.5" fill="#fff" stroke="#9B7BF2" stroke-width="3"/>`).join("");
  const labels = values.map((_, i) => `<text x="${pts[i][0]}" y="${H - 6}" text-anchor="middle" font-size="11" fill="#8C909B">${i + 1}</text>`).join("");
  return `<svg viewBox="0 0 ${W} ${H}"><defs><linearGradient id="hc" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9B7BF2" stop-opacity=".28"/><stop offset="1" stop-color="#9B7BF2" stop-opacity="0"/></linearGradient></defs>
    <path d="${area}" fill="url(#hc)"/><path d="${d}" fill="none" stroke="#9B7BF2" stroke-width="3"/>${markers}${labels}</svg>`;
}

/** Waterfall: typical trip -> factor contributions -> forecast. */
function waterfall(base, items, total) {
  const steps = [{ label: t("typical"), v: base, kind: "abs" }, ...items.map(([label, v]) => ({ label, v, kind: "rel" })), { label: t("forecast"), v: total, kind: "tot" }];
  const W = 1000, H = 320, left = 40, bottom = 66, top = 26;
  let run = 0, hi = 0;
  const bars = steps.map((s) => {
    let y0, y1;
    if (s.kind === "abs") { y0 = 0; y1 = s.v; run = s.v; }
    else if (s.kind === "rel") { y0 = run; y1 = run + s.v; run = y1; }
    else { y0 = 0; y1 = s.v; }
    hi = Math.max(hi, y0, y1);
    return { ...s, y0, y1 };
  });
  hi *= 1.1;
  const y = (v) => top + (1 - v / hi) * (H - top - bottom);
  const bw = (W - left) / steps.length;
  const grid = [0, 0.25, 0.5, 0.75, 1].map((f) => {
    const v = Math.round(hi * f);
    return `<line x1="${left}" x2="${W}" y1="${y(v)}" y2="${y(v)}" stroke="#ECEDF1"/><text x="${left - 8}" y="${y(v) + 4}" text-anchor="end" font-size="11" fill="#8C909B">${v}</text>`;
  }).join("");
  const rects = bars.map((b, i) => {
    const x = left + i * bw + bw * 0.18, w = bw * 0.64;
    const yt = y(Math.max(b.y0, b.y1)), h = Math.max(Math.abs(y(b.y0) - y(b.y1)), 2);
    const color = b.kind === "rel" ? (b.v >= 0 ? "#9B7BF2" : "#7FC86E") : "#16181D";
    const txt = b.kind === "rel" ? `${b.v >= 0 ? "+" : "−"}${fmt(Math.abs(b.v), 1)}` : fmt(b.v, 0);
    const words = b.label.split(" ");
    const lines = []; let cur = "";
    for (const w2 of words) { if ((cur + " " + w2).trim().length > 15 && cur) { lines.push(cur); cur = w2; } else cur = (cur + " " + w2).trim(); }
    lines.push(cur);
    const lab = lines.slice(0, 3).map((ln, j) => `<text x="${x + w / 2}" y="${H - bottom + 20 + j * 14}" text-anchor="middle" font-size="12" fill="#5E626C">${esc(ln)}</text>`).join("");
    return `<rect x="${x}" y="${yt}" width="${w}" height="${h}" rx="7" fill="${color}"/>
      <text x="${x + w / 2}" y="${yt - 8}" text-anchor="middle" font-size="13" font-weight="500" fill="#16181D">${txt}</text>${lab}`;
  }).join("");
  return `<svg viewBox="0 0 ${W} ${H}">${grid}${rects}</svg>`;
}

// ------------------------------------------------------------------ helpers over data

function shiftKeys() {
  return [...new Set(D.stops.map((s) => s.shift))].sort().reverse();
}
const stopsInShift = () => D.stops.filter((s) => s.shift === S.shift);

function byCause(rows) {
  const m = {};
  for (const r of rows) m[r.cause] = (m[r.cause] ?? 0) + r.dur;
  return Object.entries(m).sort((a, b) => b[1] - a[1]);
}

function truckStats(rows) {
  const m = {};
  for (const r of rows) {
    const x = (m[r.truck] ??= { minutes: 0, causes: {}, n: 0 });
    x.minutes += r.dur; x.n += 1;
    x.causes[r.cause] = (x.causes[r.cause] ?? 0) + r.dur;
  }
  return Object.entries(m).map(([truck, x]) => ({
    truck, ...x, main: Object.entries(x.causes).sort((a, b) => b[1] - a[1])[0][0],
  })).sort((a, b) => b.minutes - a.minutes);
}

function tripFactorLabel(g, r) {
  const ru = S.lang === "ru";
  switch (g) {
    case "distance": return ru ? `расстояние ${fmt(r.dist, 1)} км` : `қашықтық ${fmt(r.dist, 1)} км`;
    case "payload": return ru ? `груз ${fmt(r.pay)} т` : `жүк ${fmt(r.pay)} т`;
    case "grade": return ru ? `уклон ${fmt(r.grade, 1)}%` : `еңіс ${fmt(r.grade, 1)}%`;
    case "surface": return ru ? `покрытие: ${value(r.surf)}` : `жол жабыны: ${value(r.surf)}`;
    case "weather": return ru ? `погода: ${value(r.weather)}` : `ауа райы: ${value(r.weather)}`;
    case "queue_load": return ru ? `очередь на погрузке ${r.ql}` : `тиеудегі кезек ${r.ql}`;
    case "queue_unload": return ru ? `очередь на разгрузке ${r.qu}` : `түсірудегі кезек ${r.qu}`;
    case "truck_model": return `${ru ? "модель" : "модель"} ${r.model}`;
    case "shift_hour": return ru ? `${r.sh + 1}-й час смены` : `ауысымның ${r.sh + 1}-сағаты`;
    default: return g;
  }
}

// ------------------------------------------------------------------ header

function renderTop() {
  const nav = ["stops", "trips", "shift"].map((v) =>
    `<button data-act="view" data-v="${v}" class="${S.view === v ? "on" : ""}" title="${t(v)}" aria-label="${t(v)}">${ICON[v]}<span class="label">${t(v)}</span></button>`).join("");
  document.getElementById("top").innerHTML = `
    <div class="logo">${LOGO}Smart Mining.</div>
    <nav class="nav">${nav}</nav>
    <div class="user">
      <div class="lang">${["ru", "kz"].map((l) => `<button data-act="lang" data-v="${l}" class="${S.lang === l ? "on" : ""}">${l.toUpperCase()}</button>`).join("")}</div>
      <div class="avatar">${ICON.pick}</div>
      <div class="who"><b>${t("dispatcher")}</b><span>${t("shiftLabel")} ${esc(S.shift.slice(8, 10))}.${esc(S.shift.slice(5, 7))}, ${esc(S.shift.slice(11))}</span></div>
    </div>`;
}

const shiftSelect = () => `<select class="select" data-act="shift" aria-label="${t("shiftLabel")}">${shiftKeys().map((k) =>
  `<option value="${k}" ${k === S.shift ? "selected" : ""}>${k.slice(8, 10)}.${k.slice(5, 7)}, ${k.slice(11)}</option>`).join("")}</select>`;

// ------------------------------------------------------------------ view: stops

function renderStops() {
  const rows = stopsInShift();
  let table = rows.filter((r) => (S.cause === "all" || r.cause === S.cause) && (!S.truck || r.truck === S.truck));
  table.sort((a, b) => (a.t < b.t ? 1 : -1));
  const sel = D.stops.find((s) => s.id === S.stopId && s.shift === S.shift) || table[0] || rows[0];
  if (!sel) return `<div class="empty">${t("noData")}</div>`;
  S.stopId = sel.id;
  const color = COLORS[sel.cause];
  const idle = rows.reduce((s, r) => s + r.dur, 0);
  const hours = Array(12).fill(0);
  rows.forEach((r) => (hours[r.h] += r.dur));
  const peak = hours.indexOf(Math.max(...hours));
  const why = sel.why[S.lang];
  const topW = Math.max(...why.map(([, v]) => Math.abs(v)), 1);
  const m = D.metrics;
  const spark = D.classes.map((c) => `<i title="${esc(cause(c))}: ${fmt(m.per_class[c] ?? 0, 2)}" style="height:${Math.max(8, (m.per_class[c] ?? 0) * 100)}%;${c === sel.cause ? `background:${color}` : ""}"></i>`).join("");
  const causes = byCause(rows);
  const counts = {};
  rows.forEach((r) => (counts[r.cause] = (counts[r.cause] ?? 0) + 1));
  const tabs = [["all", rows.length], ...Object.entries(counts).sort((a, b) => b[1] - a[1])];
  const trucks = truckStats(rows);

  return `
  <section class="hero">
    <div class="col">
      <article class="card">
        <div class="row"><span class="stop-id">#${esc(sel.id)}</span>${pill(sel.cause)}</div>
        <div class="stop-meta"><span>${fmt(sel.dur)} ${t("min")}</span><span>${esc(sel.t.slice(11))}</span><span>${Math.round(sel.conf * 100)}%</span></div>
        <div class="track"><div class="bar"><i style="width:${sel.conf * 100}%;background:${color}"></i></div><span class="knob" style="left:${sel.conf * 100}%"></span></div>
        <ul class="route">
          <li>${esc(cap(value(sel.loc)))}, ${esc(value(sel.weather))}</li>
          <li>${esc(sel.truck)}, ${sel.eng ? t("engineOn") : t("engineOff")}, ${t("queueAhead")} ${sel.q}</li>
        </ul>
      </article>
      <article class="card">
        <div class="row"><h2>${t("why")}</h2><span class="muted small">${esc(cause(sel.cause))}</span></div>
        ${why.map(([p, v]) => `<div class="factor"><span>${esc(cap(p))}</span><em>+${fmt(v, 1)}</em><div class="bar"><i style="width:${(Math.abs(v) / topW) * 100}%;background:#9B7BF2"></i></div></div>`).join("")}
      </article>
      <article class="card">
        <div class="row"><h2>${t("quality")}</h2><span class="muted small">macro-F1</span></div>
        <div class="row" style="margin-top:16px;align-items:flex-end">
          <div class="spark">${spark}</div>
          <div style="text-align:right"><div class="num" style="font-size:28px">${fmt(m.f1, 3)}</div><div class="muted small">baseline ${fmt(m.f1_base, 3)}</div></div>
        </div>
      </article>
    </div>
    <div class="stage">${truckSVG(color)}</div>
    <div class="col">
      <div class="tiles">
        <article class="card tile-green"><div class="ico">${ICON.clock}</div><div class="num">${fmt(idle)}</div><div class="lbl">${t("idle")}</div></article>
        <article class="card gauge"><h2>${t("confidence")}</h2>${gauge(sel.conf)}<div class="muted small" style="text-align:center">${esc(cause(sel.cause))}</div></article>
      </div>
      <article class="card chart-card" style="flex:1">
        <div class="row"><h2>${t("hours")}</h2>${shiftSelect()}</div>
        <div class="row" style="margin:10px 0 6px"><span class="num" style="font-size:28px">${fmt(hours[peak])} <span class="muted" style="font-size:16px">${t("min")}</span></span>
          <span style="color:#7A58E0;font-weight:500">${t("peak")}: ${S.lang === "ru" ? `${peak + 1}-й час` : `${peak + 1}-сағат`}</span></div>
        ${hoursChart(hours, sel.h)}
      </article>
    </div>
  </section>

  <section class="strip" aria-label="${t("colTruck")}">
    ${trucks.slice(0, 14).map((x) => `<button data-act="truck" data-v="${esc(x.truck)}" class="${(S.truck ?? sel.truck) === x.truck ? "on" : ""}">
      <div><b>#${esc(x.truck)}</b><span>${esc(cap(cause(x.main)))}</span><br><span>${fmt(x.minutes)} ${t("min")}</span></div>${truckSVG(COLORS[x.main], "mini")}</button>`).join("")}
  </section>

  <section class="bottom">
    <article class="card">
      <div class="row"><h2>${t("causes")}</h2><span class="muted small">${fmt(idle)} ${t("min")}</span></div>
      <div class="dist">${causes.map(([c, v]) => `<i title="${esc(cause(c))}" style="flex:${v};background:${COLORS[c]}"></i>`).join("")}</div>
      <ul class="legend">${causes.map(([c, v]) => `<li><i style="background:${COLORS[c]}"></i><span>${esc(cap(cause(c)))}</span><span class="m">${fmt(v)}</span><span class="p">${Math.round((v / idle) * 100)}%</span></li>`).join("")}</ul>
    </article>
    <article class="card">
      <div class="row">
        <h2>${t("stops")}<span class="count">${table.length}</span></h2>
        <div class="tabs" role="tablist">${tabs.map(([c, n]) => `<button role="tab" data-act="cause" data-v="${c}" class="${S.cause === c ? "on" : ""}">${c === "all" ? t("all") : esc(cap(cause(c)))}<b>${n}</b></button>`).join("")}</div>
      </div>
      <div class="table">
        <div class="thead"><span>${t("colId")}</span><span>${t("colTime")}</span><span>${t("colTruck")}</span><span>${t("colPlace")}</span><span class="r">${t("colMin")}</span><span>${t("colCause")}</span><span>${t("colConf")}</span></div>
        <div class="tbody">${table.slice(0, 80).map((r) => `<button class="tr ${r.id === sel.id ? "on" : ""}" data-act="stop" data-v="${r.id}">
          <span>${esc(r.id)}</span><span>${esc(r.t.slice(11))}</span><span>${esc(r.truck)}</span><span>${esc(cap(value(r.loc)))}</span>
          <span class="r">${fmt(r.dur)}</span><span>${pill(r.cause)}</span>
          <span class="conf"><span class="bar"><i style="width:${r.conf * 100}%;background:${COLORS[r.cause]}"></i></span>${Math.round(r.conf * 100)}%</span></button>`).join("")}</div>
      </div>
    </article>
  </section>`;
}

// ------------------------------------------------------------------ view: trips

const RANGES = { pay: [30, 250, 1], dist: [2, 7, 0.1], grade: [0, 10, 0.1], ql: [0, 6, 1], qu: [0, 6, 1], sh: [0, 11, 1] };

function currentTrip() {
  if (S.tripMode === "whatif") return S.wi;
  return D.trips.find((x) => x.id === S.tripId) || D.trips[0];
}

function slider(key, label, r) {
  const [lo, hi, step] = RANGES[key];
  const v = r[key];
  const p = ((v - lo) / (hi - lo)) * 100;
  const shown = step < 1 ? fmt(v, 1) : fmt(v);
  return `<label class="field"><span class="row"><span>${label}</span><span>${shown}</span></span>
    <input type="range" min="${lo}" max="${hi}" step="${step}" value="${v}" data-act="wi" data-k="${key}" style="--p:${p}%"></label>`;
}

const chips = (key, label, options, cur, fmtFn) => `<div class="field"><span>${label}</span><div class="chips">${options.map((o) =>
  `<button data-act="wichip" data-k="${key}" data-v="${esc(o)}" class="${o === cur ? "on" : ""}">${esc(fmtFn(o))}</button>`).join("")}</div></div>`;

function renderTrips() {
  const r = currentTrip();
  const f = forecast(r, D.trip_model);
  const shown = f.factors.filter(([, v]) => Math.abs(v) >= 0.1);
  const top = shown.slice(0, 6);
  const topAbs = Math.max(...top.map(([, v]) => Math.abs(v)), 1);
  const rest = f.raw - f.base - top.reduce((s, [, v]) => s + v, 0);
  const wfItems = top.map(([g, v]) => [tripFactorLabel(g, r), v]);
  if (Math.abs(rest) >= 0.1) wfItems.push([t("other"), rest]);
  const delta = f.minutes - f.base;
  const spec = D.trip_model.spec;
  const surfaces = [...new Set(D.trips.map((x) => x.surf))].sort();
  const weathers = ["clear", ...spec.weathers];

  const left = S.tripMode === "list"
    ? `<div class="trip-list">${D.trips.slice(0, 120).map((x) => `<button data-act="trip" data-v="${x.id}" class="${x.id === r.id ? "on" : ""}">
        <b>${esc(x.id)}</b><span>${fmt(forecast(x, D.trip_model).minutes)} ${t("min")}</span><span>${esc(x.model)}, ${fmt(x.pay)} т, ${fmt(x.dist, 1)} км</span></button>`).join("")}</div>`
    : `${slider("pay", t("payload"), r)}${slider("dist", t("distance"), r)}${slider("grade", t("grade"), r)}
       ${slider("ql", t("ql"), r)}${slider("qu", t("qu"), r)}${slider("sh", t("sh"), { ...r, sh: r.sh })}
       ${chips("surf", t("surface"), surfaces, r.surf, value)}${chips("weather", t("weather"), weathers, r.weather, value)}
       ${chips("model", t("model"), spec.models, r.model, (x) => x)}`;

  return `
  <section class="hero" style="min-height:520px">
    <div class="col">
      <article class="card" style="flex:1">
        <h2>${t("params")}</h2>
        <div class="seg">${["list", "whatif"].map((m) => `<button data-act="mode" data-v="${m}" class="${S.tripMode === m ? "on" : ""}">${m === "list" ? t("fromList") : t("whatIf")}</button>`).join("")}</div>
        ${left}
      </article>
    </div>
    <div class="stage">${truckSVG("#9B7BF2")}<div class="caption">${esc(r.model)}, ${fmt(r.pay)} т, ${fmt(r.dist, 1)} км, ${esc(value(r.surf))}</div></div>
    <div class="col">
      <div class="tiles">
        <article class="card tile-green"><div class="ico">${ICON.clock}</div><div class="num">${fmt(f.minutes)}</div><div class="lbl">${t("forecast")}, ${t("min")}</div></article>
        <article class="card">
          <h2>${t("typical")}</h2>
          <div class="num-xl" style="margin-top:22px">${fmt(f.base)} <span class="muted" style="font-size:18px">${t("min")}</span></div>
          <span class="delta" style="margin-top:14px;background:${delta >= 0 ? "#EFE9FE" : "#E3F5DC"};color:${delta >= 0 ? "#7A58E0" : "#3F7F2F"}">${delta >= 0 ? "+" : "−"}${fmt(Math.abs(delta), 1)} ${t("min")} ${t("vsTypical")}</span>
        </article>
      </div>
      <article class="card" style="flex:1">
        <div class="row"><h2>${t("factors")}</h2><span class="pill" style="background:var(--amber-soft)">${esc(value(r.weather))}</span></div>
        ${top.map(([g, v]) => `<div class="factor"><span>${esc(cap(tripFactorLabel(g, r)))}</span><em>${v >= 0 ? "+" : "−"}${fmt(Math.abs(v), 1)}</em>
          <div class="bar"><i style="width:${(Math.abs(v) / topAbs) * 100}%;background:${v >= 0 ? "#9B7BF2" : "#7FC86E"}"></i></div></div>`).join("")}
      </article>
    </div>
  </section>
  <section class="card chart-card" style="margin-top:16px">
    <div class="row"><h2>${t("build")}</h2><span class="muted small">${esc(r.id ?? "")}</span></div>
    ${waterfall(f.base, wfItems, f.minutes)}
  </section>`;
}

// ------------------------------------------------------------------ view: shift

function renderShift() {
  const rows = stopsInShift();
  const causes = byCause(rows);
  const idle = rows.reduce((s, r) => s + r.dur, 0);
  const trucks = truckStats(rows).slice(0, 8);
  const maxT = Math.max(...trucks.map((x) => x.minutes), 1);
  const maxC = Math.max(...causes.map(([, v]) => v), 1);
  const [c0, v0] = causes[0] ?? ["no_reason", 0];
  const share = Math.round((v0 / Math.max(idle, 1)) * 100);
  const banner = S.lang === "ru"
    ? `Больше всего теряем на причине «${cause(c0)}»: ${fmt(v0)} мин (${share}% простоя).`
    : `Ең көп уақыт «${cause(c0)}» себебінен жоғалады: ${fmt(v0)} мин (тоқтаудың ${share}%).`;
  return `
  <section class="kpis">
    <article class="card"><div class="muted">${t("total")}</div><div class="num-xl" style="margin-top:12px">${fmt(idle)}</div></article>
    <article class="card"><div class="muted">${t("count")}</div><div class="num-xl" style="margin-top:12px">${rows.length}</div></article>
    <article class="card"><div class="muted">${t("main")}</div><div class="num" style="margin:14px 0 12px">${esc(cap(cause(c0)))}</div>
      <div class="bar"><i style="width:${share}%;background:${COLORS[c0]}"></i></div></article>
    <article class="card"><div class="muted">${t("shiftLabel")}</div><div style="margin-top:16px">${shiftSelect()}</div></article>
  </section>
  <div class="banner">${esc(banner)}</div>
  <section class="strip">${truckStats(rows).slice(0, 14).map((x) => `<button data-act="truckjump" data-v="${esc(x.truck)}">
      <div><b>#${esc(x.truck)}</b><span>${esc(cap(cause(x.main)))}</span><br><span>${fmt(x.minutes)} ${t("min")}</span></div>${truckSVG(COLORS[x.main], "mini")}</button>`).join("")}</section>
  <section class="two">
    <article class="card"><h2>${t("causes")}</h2>
      ${causes.map(([c, v]) => `<div class="hbar"><span>${esc(cap(cause(c)))}</span><span class="track2"><i style="width:${(v / maxC) * 100}%;background:${COLORS[c]}"></i></span><span class="v">${fmt(v)}</span></div>`).join("")}
    </article>
    <article class="card"><h2>${t("trucksLoss")}</h2>
      ${trucks.map((x) => `<div class="hbar" style="grid-template-columns:110px 1fr 48px"><span>${esc(x.truck)}</span>
        <span class="track2" style="width:${(x.minutes / maxT) * 100}%">${Object.entries(x.causes).sort((a, b) => b[1] - a[1]).map(([c, v]) =>
          `<i title="${esc(cause(c))}: ${fmt(v)} ${t("min")}" style="flex:${v};background:${COLORS[c]}"></i>`).join("")}</span><span class="v">${fmt(x.minutes)}</span></div>`).join("")}
    </article>
  </section>`;
}

// ------------------------------------------------------------------ render and events

function render() {
  document.documentElement.lang = S.lang === "kz" ? "kk" : "ru";
  renderTop();
  const view = document.getElementById("view");
  view.innerHTML = S.view === "stops" ? renderStops() : S.view === "trips" ? renderTrips() : renderShift();
  const url = new URL(location.href);
  url.searchParams.set("tab", S.view);
  url.searchParams.set("lang", S.lang);
  history.replaceState(null, "", url);
}

document.addEventListener("click", (e) => {
  const el = e.target.closest("[data-act]");
  if (!el || el.tagName === "SELECT" || el.type === "range") return;
  const v = el.dataset.v;
  switch (el.dataset.act) {
    case "view": S.view = v; break;
    case "lang": S.lang = v; break;
    case "cause": S.cause = v; S.stopId = null; break;
    case "stop": S.stopId = v; break;
    case "truck": S.truck = S.truck === v ? null : v; S.stopId = null; break;
    case "truckjump": S.view = "stops"; S.truck = v; S.stopId = null; break;
    case "mode":
      S.tripMode = v;
      if (v === "whatif" && !S.wi) S.wi = { ...currentTripFromList(), id: null };
      break;
    case "trip": S.tripId = v; break;
    case "wichip": S.wi[el.dataset.k] = v; break;
    default: return;
  }
  render();
});

function currentTripFromList() {
  return D.trips.find((x) => x.id === S.tripId) || D.trips[0];
}

document.addEventListener("change", (e) => {
  if (e.target.dataset.act === "shift") { S.shift = e.target.value; S.stopId = null; S.truck = null; render(); }
});

document.addEventListener("input", (e) => {
  const el = e.target;
  if (el.dataset.act !== "wi") return;
  S.wi[el.dataset.k] = Number(el.value);
  const focusKey = el.dataset.k;
  render();
  document.querySelector(`input[data-k="${focusKey}"]`)?.focus();
});

fetch("data/demo.json")
  .then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
  .then((data) => {
    D = data;
    S.shift = shiftKeys()[0];
    render();
  })
  .catch(() => {
    document.getElementById("view").innerHTML = `<div class="empty">${UI.noData[L()]}</div>`;
  });
