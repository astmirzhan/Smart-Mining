import { motion } from "framer-motion";
import { Check, Clock3, Download, Filter, PenLine, SearchCheck, Timer, Truck as TruckIcon, Undo2, Wrench } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Area, AreaChart, Cell, Pie, PieChart, ReferenceDot, ReferenceLine, ResponsiveContainer, Tooltip, XAxis } from "recharts";
import { api, type Label, type Meta, type Stop } from "../lib/api";
import { cap, COLORS, GROUPS, shiftLabel, soft, useT } from "../lib/i18n";
import { Bar, Card, Gauge, Pill, Segmented } from "../components/ui";

interface Props {
  meta: Meta;
  stops: Stop[];
  shift: string;
  onShift: (s: string) => void;
  initialGroup?: string;
}

export function StopsView({ meta, stops, shift, onShift, initialGroup = "all" }: Props) {
  const T = useT();
  const [group, setGroup] = useState(initialGroup);
  const [truck, setTruck] = useState<string | null>(null);
  const [selId, setSelId] = useState<string | null>(null);
  const [labels, setLabels] = useState<Record<string, Label>>({});
  const [picking, setPicking] = useState(false);
  const tableRef = useRef<HTMLElement>(null);

  useEffect(() => {
    let live = true;
    api.labels(shift).then((l) => live && setLabels(l)).catch(() => {});
    return () => { live = false; };
  }, [shift]);
  useEffect(() => setPicking(false), [selId]);

  const decide = (s: Stop, cause: string) =>
    api.label(s.id, cause).then((l) => { setLabels((x) => ({ ...x, [s.id]: l })); setPicking(false); }).catch(() => {});
  const undo = (s: Stop) =>
    api.unlabel(s.id).then(() => setLabels((x) => { const y = { ...x }; delete y[s.id]; return y; })).catch(() => {});
  const focusGroup = (g: string) => {
    setGroup(g); setSelId(null); setTruck(null);
    tableRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  const sorted = useMemo(() => [...stops].sort((a, b) => (a.t < b.t ? 1 : -1)), [stops]);
  const low = (s: Stop) => s.conf < meta.review_conf;
  const inGroup = (s: Stop, key: string) => {
    if (key === "review") return low(s);
    if (key === "long") return s.dur >= meta.long_stop_min;
    if (key === "breakdown") return s.cause === "breakdown";
    const causes = GROUPS.find((g) => g.key === key)?.causes;
    return !causes || causes.includes(s.cause);
  };
  const table = useMemo(
    () => sorted.filter((s) => inGroup(s, group) && (!truck || s.truck === truck)),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [sorted, group, truck, meta.review_conf, meta.long_stop_min]);
  const sel = sorted.find((s) => s.id === selId) ?? table[0] ?? sorted[0];

  const idle = stops.reduce((a, s) => a + s.dur, 0);
  const hours = useMemo(() => {
    const h = Array.from({ length: 12 }, (_, i) => ({ h: i + 1, m: 0 }));
    stops.forEach((s) => (h[s.h].m += s.dur));
    return h;
  }, [stops]);
  const peak = hours.reduce((a, b) => (b.m > a.m ? b : a), hours[0]);
  const byCause = useMemo(() => {
    const m: Record<string, number> = {};
    stops.forEach((s) => (m[s.cause] = (m[s.cause] ?? 0) + s.dur));
    return Object.entries(m).sort((a, b) => b[1] - a[1]).map(([cause, minutes]) => ({ cause, minutes }));
  }, [stops]);
  const trucks = useMemo(() => {
    const m: Record<string, { minutes: number; n: number; causes: Record<string, number> }> = {};
    stops.forEach((s) => {
      const x = (m[s.truck] ??= { minutes: 0, n: 0, causes: {} });
      x.minutes += s.dur; x.n += 1; x.causes[s.cause] = (x.causes[s.cause] ?? 0) + s.dur;
    });
    return Object.entries(m)
      .map(([id, x]) => ({ id, ...x, main: Object.entries(x.causes).sort((a, b) => b[1] - a[1])[0][0] }))
      .sort((a, b) => b.minutes - a.minutes);
  }, [stops]);
  const groupCount = (key: string) => stops.filter((s) => inGroup(s, key) && (!truck || s.truck === truck)).length;

  if (!sel) return null;
  const color = COLORS[sel.cause];
  const why = sel.why[T.lang];
  const selTruck = trucks.find((x) => x.id === sel.truck);
  const label = labels[sel.id];
  const lowLeft = stops.filter((s) => low(s) && !labels[s.id]).length;
  const attention: { key: string; n: number; text: string; icon: typeof Timer; tone: string }[] = [
    { key: "long", n: stops.filter((s) => s.dur >= meta.long_stop_min).length,
      text: `${T.t("longStops")}, ${T.t("fromMin")} ${meta.long_stop_min} ${T.t("min")}`, icon: Timer, tone: "#EEE8FD" },
    { key: "breakdown", n: stops.filter((s) => s.cause === "breakdown").length, text: T.t("breakdowns"), icon: Wrench, tone: "#FCE3DF" },
    { key: "review", n: lowLeft, text: T.t("left"), icon: SearchCheck, tone: "#FDF1DC" },
  ];

  return (
    <div className="space-y-4">
      <section aria-label={T.t("attention")} className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
        {attention.map(({ key, n, text, icon: Icon, tone }) => (
          <button key={key} onClick={() => focusGroup(key)}
            className={`flex items-center gap-3.5 rounded-[20px] bg-white/70 px-4 py-3 text-left transition-colors hover:bg-white ${group === key ? "ring-2 ring-violet" : ""}`}>
            <span className="grid h-10 w-10 flex-none place-items-center rounded-xl" style={{ background: tone }}><Icon size={19} strokeWidth={1.8} /></span>
            <span className="text-[26px] font-medium leading-none tracking-[-0.03em]">{n}</span>
            <span className="text-[14px] leading-tight text-muted">{text}</span>
          </button>
        ))}
      </section>

      <section className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:min-h-[540px] xl:grid-cols-[minmax(300px,340px)_minmax(0,1fr)_minmax(340px,420px)]">
        {/* left column */}
        <div className="relative z-10 flex flex-col gap-4">
          <Card>
            <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-2">
              <span className="text-[24px] font-medium tracking-[-0.02em] sm:text-[28px]">#{sel.id}</span>
              <Pill color={color}>{cap(T.cause(sel.cause))}</Pill>
            </div>
            <div className="mt-5 flex justify-between gap-2 text-[15px] sm:text-[16px]">
              <span>{T.fmt(sel.dur)} {T.t("min")}</span>
              <span>{sel.t.slice(11)}</span>
              <span>{sel.truck}</span>
            </div>
            <div className="relative mb-5 mt-3">
              <Bar value={sel.conf} color={color} />
              <motion.span className="absolute top-1/2 h-0 w-0 -translate-y-1/2 border-y-[8px] border-l-[13px] border-y-transparent border-l-ink"
                initial={false} animate={{ left: `calc(${sel.conf * 100}% - 6px)` }} transition={{ duration: 0.5 }} />
            </div>
            <ol className="relative space-y-3 text-[15px]">
              {why.slice(0, 2).map(([phrase], i) => (
                <li key={phrase} className="relative flex items-start gap-3">
                  <span className={`mt-[6px] h-[9px] w-[9px] flex-none rounded-full border-[1.5px] border-muted ${i === 1 ? "bg-muted" : ""}`} />
                  {i === 1 && <span className="absolute left-[4px] top-[-14px] h-[16px] border-l-[1.5px] border-dashed border-[#C9CCD4]" />}
                  <span>{cap(phrase)}</span>
                </li>
              ))}
            </ol>
          </Card>

          <Card>
            <h2 className="h-card">{T.t("decision")}</h2>
            {label ? (
              <div className="mt-4 flex items-center justify-between gap-3">
                <span className="flex items-center gap-2 text-[15px] font-medium">
                  <span className={`grid h-7 w-7 place-items-center rounded-full ${label.verdict === "ok" ? "bg-[#E3F5DC] text-lime-deep" : "bg-violet-soft text-violet-deep"}`}>
                    {label.verdict === "ok" ? <Check size={16} strokeWidth={2.4} /> : <PenLine size={15} strokeWidth={2} />}
                  </span>
                  {label.verdict === "ok" ? T.t("confirmed") : `${T.t("fixedTo")}: ${T.cause(label.cause)}`}
                </span>
                <button onClick={() => undo(sel)} title={T.t("undo")} aria-label={T.t("undo")}
                  className="grid h-9 w-9 place-items-center rounded-xl border border-line text-muted hover:text-ink"><Undo2 size={16} /></button>
              </div>
            ) : picking ? (
              <div className="mt-3">
                <div className="mb-2 text-[13px] text-muted">{T.t("pickCause")}</div>
                <div className="flex flex-wrap gap-1.5">
                  {meta.classes.filter((c) => c !== sel.cause).map((c) => (
                    <button key={c} onClick={() => decide(sel, c)}
                      className="rounded-[10px] px-2.5 py-1 text-[13px] text-ink transition-opacity hover:opacity-75" style={{ background: soft(COLORS[c], 0.25) }}>
                      {cap(T.cause(c))}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="mt-4 grid grid-cols-2 gap-2">
                <button onClick={() => decide(sel, sel.cause)}
                  className="flex items-center justify-center gap-2 rounded-xl bg-ink px-3 py-2.5 text-[15px] font-medium text-white hover:opacity-85">
                  <Check size={17} strokeWidth={2.2} /> {T.t("correct")}
                </button>
                <button onClick={() => setPicking(true)}
                  className="flex items-center justify-center gap-2 rounded-xl border border-line px-3 py-2.5 text-[15px] font-medium hover:bg-[#F4F4F7]">
                  <PenLine size={16} strokeWidth={2} /> {T.t("fix")}
                </button>
              </div>
            )}
          </Card>

          <Card className="!py-4">
            <div className="flex items-center gap-3">
              <span className="grid h-12 w-12 place-items-center rounded-2xl bg-[#F2F2F5]"><TruckIcon size={22} strokeWidth={1.7} /></span>
              <div className="flex-1">
                <div className="text-[17px] font-medium">{sel.truck}</div>
                <div className="text-[13px] text-muted">{selTruck?.n ?? 0} {T.t("stopsOfTruck")}, {T.fmt(selTruck?.minutes ?? 0)} {T.t("min")}</div>
              </div>
              <button onClick={() => setTruck(truck === sel.truck ? null : sel.truck)}
                aria-label={truck ? T.t("showAll") : T.t("showTruck")} title={truck ? T.t("showAll") : T.t("showTruck")}
                className={`grid h-11 w-11 place-items-center rounded-xl border transition-colors ${truck === sel.truck ? "border-violet-deep bg-violet-soft text-violet-deep" : "border-line text-muted hover:text-ink"}`}>
                <Filter size={18} strokeWidth={1.8} />
              </button>
            </div>
          </Card>
        </div>

        {/* center: idle by hour */}
        <div className="relative z-10 flex flex-col md:order-last md:col-span-2 xl:order-none xl:col-span-1">
          <Card className="flex flex-1 flex-col">
            <div className="flex items-center justify-between gap-3">
              <h2 className="h-card">{T.t("hours")}</h2>
              <select value={shift} onChange={(e) => { onShift(e.target.value); setSelId(null); setTruck(null); }}
                aria-label={T.t("shift")} className="rounded-xl bg-[#F2F2F5] px-3 py-2 text-[14px] outline-none">
                {meta.shifts.map((s) => <option key={s} value={s}>{shiftLabel(s)}</option>)}
              </select>
            </div>
            <div className="mt-3 flex items-baseline justify-between">
              <span className="text-[26px] font-medium tracking-[-0.03em] sm:text-[30px]">{T.fmt(peak.m)} <span className="text-[16px] text-muted">{T.t("min")}</span></span>
              <span className="font-medium text-violet-deep">{T.t("peak")}: {T.hour(peak.h)}</span>
            </div>
            <div className="mt-4 h-[240px] sm:h-[280px] xl:h-auto xl:min-h-[300px] xl:flex-1">
              <ResponsiveContainer>
                <AreaChart data={hours} margin={{ top: 12, right: 8, left: 8, bottom: 0 }}>
                  <defs>
                    <linearGradient id="area" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0" stopColor="#A285F4" stopOpacity={0.32} />
                      <stop offset="1" stopColor="#A285F4" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="h" tickLine={false} axisLine={false} tick={{ fill: "#8B8F9A", fontSize: 11 }} />
                  <Tooltip cursor={{ stroke: "#A285F4", strokeDasharray: "4 4" }} formatter={(v: number) => [`${T.fmt(v)} ${T.t("min")}`, ""]}
                    labelFormatter={(h) => T.hour(Number(h))} contentStyle={{ borderRadius: 12, border: "none", boxShadow: "0 8px 24px -12px rgba(0,0,0,.3)" }} />
                  <Area type="monotone" dataKey="m" stroke="#A285F4" strokeWidth={3} fill="url(#area)" animationDuration={600} />
                  <ReferenceLine x={sel.h + 1} stroke="#A285F4" strokeDasharray="4 4" />
                  <ReferenceDot x={sel.h + 1} y={hours[sel.h].m} r={6} fill="#fff" stroke="#A285F4" strokeWidth={3} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </Card>
        </div>

        {/* right column */}
        <div className="relative z-10 flex flex-col gap-4">
          <div className="grid grid-cols-2 gap-4 2xl:grid-cols-[188px_1fr]">
            <Card className="relative overflow-hidden !bg-lime text-center">
              <svg className="absolute inset-x-0 top-0 h-[70px] w-full" viewBox="0 0 200 70" preserveAspectRatio="none" aria-hidden>
                <path d="M0 0h200v36c-32 20-62-14-102 4S30 56 0 38z" fill="#fff" fillOpacity=".45" />
              </svg>
              <Clock3 className="relative mx-auto mt-6" size={36} strokeWidth={1.6} />
              <div className="relative mt-5 text-[28px] font-medium leading-none tracking-[-0.03em] sm:text-[34px]">{T.fmt(idle)}</div>
              <div className="relative mt-2 text-[14px] text-lime-deep">{T.t("idle")}</div>
            </Card>
            <Card>
              <h2 className="h-card">{T.t("confidence")}</h2>
              <p className="mt-1 hidden text-[13px] text-muted sm:block">{T.t("confidenceHint")}</p>
              <div className="mx-auto mt-2 max-w-[230px]"><Gauge value={sel.conf} /></div>
              {low(sel) && <div className="mt-1 text-center text-[13px] font-medium text-[#B7791F]">{T.t("reviewHint")}</div>}
            </Card>
          </div>
        <Card className="flex-1">
          <h2 className="h-card">{T.t("causes")}</h2>
          <div className="relative mx-auto mt-2 h-[220px] max-w-[280px]">
            <ResponsiveContainer>
              <PieChart>
                <Pie data={byCause} dataKey="minutes" nameKey="cause" innerRadius={72} outerRadius={104} paddingAngle={2} cornerRadius={6} stroke="none" animationDuration={600}>
                  {byCause.map((d) => <Cell key={d.cause} fill={COLORS[d.cause]} />)}
                </Pie>
                <Tooltip formatter={(v: number, _n, p) => [`${T.fmt(v)} ${T.t("min")}`, cap(T.cause(p.payload.cause))]}
                  contentStyle={{ borderRadius: 12, border: "none", boxShadow: "0 8px 24px -12px rgba(0,0,0,.3)" }} />
              </PieChart>
            </ResponsiveContainer>
            <div className="pointer-events-none absolute inset-0 grid place-items-center text-center">
              <div><div className="text-[28px] font-medium tracking-[-0.03em]">{T.fmt(idle)}</div><div className="text-[13px] text-muted">{T.t("min")}</div></div>
            </div>
          </div>
          <div className="mt-4 grid grid-cols-2 gap-4 border-t border-line pt-4">
            <div><div className="text-[14px] text-muted">{T.t("stopsCount")}</div><div className="text-[30px] font-medium tracking-[-0.03em]">{stops.length}</div></div>
            <div><div className="text-[14px] text-muted">{T.t("mainCause")}</div>
              <div className="mt-1 flex items-center gap-2 text-[17px] font-medium"><span className="h-2.5 w-2.5 rounded-full" style={{ background: COLORS[byCause[0].cause] }} />{cap(T.cause(byCause[0].cause))}</div>
              <div className="text-[13px] text-muted">{Math.round((byCause[0].minutes / idle) * 100)}%</div></div>
          </div>
        </Card>

        </div>
      </section>

      {/* truck strip */}
      <section className="scroll-none flex snap-x gap-3 overflow-x-auto rounded-[20px] pb-2 pt-1" aria-label={T.t("colTruck")}>
        {trucks.slice(0, 14).map((x) => {
          const on = (truck ?? sel.truck) === x.id;
          return (
            <button key={x.id} onClick={() => { setTruck(truck === x.id ? null : x.id); setSelId(null); }}
              className={`flex h-[96px] flex-none basis-[230px] snap-start items-center justify-between gap-3 rounded-[20px] px-5 text-left transition-all sm:h-[104px] sm:basis-[260px] ${on ? "bg-white text-ink shadow-lift" : "bg-white/50 text-muted hover:bg-white/80"}`}>
              <div>
                <div className="whitespace-nowrap text-[17px] font-medium tracking-[-0.01em] sm:text-[19px]">#{x.id}</div>
                <div className="mt-1 max-w-[120px] truncate text-[14px]">{cap(T.cause(x.main))}</div>
                <div className="text-[14px]">{T.fmt(x.minutes)} {T.t("min")}</div>
              </div>
              <div className={`flex h-2.5 w-[64px] flex-none gap-[2px] sm:w-[76px] overflow-hidden rounded-full ${on ? "" : "opacity-60"}`}>
                {Object.entries(x.causes).sort((p, q) => q[1] - p[1]).map(([c, v]) => (
                  <span key={c} title={`${T.cause(c)}: ${T.fmt(v)} ${T.t("min")}`} style={{ flex: v, background: COLORS[c] }} />
                ))}
              </div>
            </button>
          );
        })}
      </section>

      {/* stops table */}
      <section ref={tableRef} className="scroll-mt-4">
        <Card>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="h-card flex items-center gap-3">{T.t("stops")}
              <span className="rounded-[9px] border border-line px-2.5 py-0.5 text-[14px] font-medium">{table.length}</span>
              {group === "long" && <span className="text-[14px] font-normal text-muted">{T.t("long")}</span>}
              {group === "breakdown" && <span className="text-[14px] font-normal text-muted">{cap(T.cause("breakdown"))}</span>}
              {Object.keys(labels).length > 0 && (
                <a href="/api/feedback.csv" className="inline-flex items-center gap-1.5 rounded-[10px] bg-[#F2F2F5] px-2.5 py-1 text-[13px] font-normal text-muted hover:text-ink">
                  <Download size={14} /> {T.t("exportCsv")}
                </a>
              )}</h2>
            <div className="w-full min-w-0 md:w-auto">
            <Segmented label="groups" value={group} onChange={(g) => { setGroup(g); setSelId(null); }}
              options={["all", ...GROUPS.map((g) => g.key), "review"].map((k) => ({
                value: k, label: <>{T.t(k as "all")} <b className="ml-1 font-medium">{groupCount(k)}</b></>,
              }))} />
            </div>
          </div>
          <div className="mt-5 hidden grid-cols-[1fr_1fr_1.3fr_.8fr_.5fr_1.6fr] gap-3 px-5 text-[13.5px] text-muted md:grid">
            <span>{T.t("colId")}</span><span>{T.t("colTruck")}</span><span>{T.t("colPlace")}</span><span>{T.t("colTime")}</span>
            <span className="text-right">{T.t("colMin")}</span><span className="text-right">{T.t("colCause")}</span>
          </div>
          <div className="scroll-none mt-4 max-h-[420px] space-y-2 overflow-y-auto p-0.5 md:mt-2 md:max-h-[352px]">
            {table.slice(0, 60).map((s) => (
              <motion.button layout="position" key={s.id} onClick={() => setSelId(s.id)}
                className={`w-full rounded-2xl border px-4 py-3 text-left text-[15px] transition-colors md:grid md:h-[64px] md:grid-cols-[1fr_1fr_1.3fr_.8fr_.5fr_1.6fr] md:items-center md:gap-3 md:px-5 md:py-0 ${s.id === sel.id ? "border-violet bg-white shadow-[0_10px_24px_-18px_rgba(123,91,228,.7)]" : "border-[#F1F1F4] bg-[#FAFAFB] hover:bg-[#F4F4F7]"}`}>
                <span className="flex items-center justify-between gap-2 md:contents">
                  <span className="flex items-center gap-1.5 font-medium md:font-normal">{s.id}
                    {labels[s.id] ? <Check size={15} strokeWidth={2.4} className="text-lime-deep" aria-label={T.t("checked")} />
                      : low(s) && <span className="h-2 w-2 rounded-full bg-[#F1AC3B]" title={T.t("reviewHint")} />}</span>
                  <span className="md:hidden"><Pill color={COLORS[s.cause]}>{cap(T.cause(s.cause))}</Pill></span>
                </span>
                <span className="mt-1 block text-[13.5px] text-muted md:hidden">{s.truck}, {cap(T.value(s.loc))}, {s.t.slice(11)}, {T.fmt(s.dur)} {T.t("min")}</span>
                <span className="hidden md:block">{s.truck}</span><span className="hidden truncate md:block">{cap(T.value(s.loc))}</span>
                <span className="hidden md:block">{s.t.slice(11)}</span>
                <span className="hidden text-right md:block">{T.fmt(s.dur)}</span>
                <span className="hidden text-right md:block"><Pill color={COLORS[s.cause]}>{cap(T.cause(s.cause))}</Pill></span>
              </motion.button>
            ))}
          </div>
        </Card>
      </section>
    </div>
  );
}
