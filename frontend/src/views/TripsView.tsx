import { motion } from "framer-motion";
import { Gauge as GaugeIcon, Timer } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Bar as RBar, BarChart, Cell, LabelList, ResponsiveContainer, XAxis, YAxis } from "recharts";
import { api, type Forecast, type Meta, type Trip } from "../lib/api";
import { cap, useT } from "../lib/i18n";
import { Bar, Card, Pill, Segmented } from "../components/ui";

const RANGES: Record<"pay" | "dist" | "grade" | "ql" | "qu" | "sh", [number, number, number]> = {
  pay: [30, 250, 1], dist: [2, 7, 0.1], grade: [0, 10, 0.1], ql: [0, 6, 1], qu: [0, 6, 1], sh: [0, 11, 1],
};

export function TripsView({ meta, trips }: { meta: Meta; trips: Trip[] }) {
  const T = useT();
  const [mode, setMode] = useState<"list" | "whatif">("list");
  const [tripId, setTripId] = useState(trips[0]?.id);
  const [wi, setWi] = useState<Trip>(() => ({ ...trips[0], id: undefined }));
  const trip = mode === "list" ? trips.find((x) => x.id === tripId) ?? trips[0] : wi;
  const [fc, setFc] = useState<Forecast | null>(null);

  useEffect(() => {
    let live = true;
    const h = setTimeout(() => api.forecast(trip).then((f) => live && setFc(f)).catch(() => {}), 60);
    return () => { live = false; clearTimeout(h); };
  }, [trip]);

  const shown = (fc?.factors ?? []).filter(([, v]) => Math.abs(v) >= 0.1).slice(0, 6);
  const top = Math.max(...shown.map(([, v]) => Math.abs(v)), 1);
  const delta = fc ? fc.minutes - fc.base : 0;

  const waterfall = useMemo(() => {
    if (!fc) return [];
    const rest = fc.minutes - fc.base - shown.reduce((s, [, v]) => s + v, 0);
    const steps: { name: string; v: number; kind: "abs" | "rel" | "tot" }[] = [
      { name: T.lang === "ru" ? "Обычный" : "Әдеттегі", v: fc.base, kind: "abs" },
      ...shown.map(([g, v]) => ({ name: T.tripShort(g), v, kind: "rel" as const })),
      ...(Math.abs(rest) >= 0.1 ? [{ name: T.t("rest"), v: rest, kind: "rel" as const }] : []),
      { name: T.lang === "ru" ? "Прогноз" : "Болжам", v: fc.minutes, kind: "tot" },
    ];
    let run = 0;
    return steps.map((s) => {
      const y0 = s.kind === "rel" ? run : 0;
      const y1 = s.kind === "rel" ? run + s.v : s.v;
      if (s.kind !== "tot") run = y1;
      const label = s.kind === "rel" ? `${s.v >= 0 ? "+" : "−"}${T.fmt(Math.abs(s.v), 1)}` : T.fmt(s.v);
      return { ...s, low: Math.min(y0, y1), size: Math.max(Math.abs(y1 - y0), 0.25), label };
    });
  }, [fc, shown, trip, T]);

  // Start the axis near the smallest step so small contributions stay visible.
  const floor = waterfall.length ? Math.max(0, Math.floor(Math.min(...waterfall.filter((d) => d.kind === "rel").map((d) => d.low), waterfall[0].v) * 0.82)) : 0;

  const slider = (key: keyof typeof RANGES, label: string) => {
    const [lo, hi, step] = RANGES[key];
    const v = wi[key];
    return (
      <label key={key} className="block">
        <span className="flex justify-between text-[14px]"><span className="text-muted">{label}</span><span className="font-medium">{step < 1 ? T.fmt(v, 1) : T.fmt(v)}</span></span>
        <input type="range" min={lo} max={hi} step={step} value={v} className="mt-2 w-full"
          style={{ ["--p" as string]: `${((v - lo) / (hi - lo)) * 100}%` }}
          onChange={(e) => setWi({ ...wi, [key]: Number(e.target.value) })} />
      </label>
    );
  };
  const chips = (key: "surf" | "weather" | "model", label: string, options: string[], show: (o: string) => string) => (
    <div key={key}>
      <div className="text-[14px] text-muted">{label}</div>
      <div className="mt-2 flex flex-wrap gap-1.5">
        {options.map((o) => (
          <button key={o} onClick={() => setWi({ ...wi, [key]: o })}
            className={`rounded-[10px] px-3 py-1.5 text-[13.5px] transition-colors ${wi[key] === o ? "bg-violet-soft font-medium text-violet-deep" : "bg-[#F2F2F5] text-muted hover:text-ink"}`}>
            {show(o)}
          </button>
        ))}
      </div>
    </div>
  );

  return (
    <div className="space-y-4">
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-[minmax(280px,340px)_minmax(0,1fr)] xl:min-h-[520px]">
        <div className="relative z-10 flex flex-col">
          <Card className="flex-1">
            <h2 className="h-card">{T.t("params")}</h2>
            <div className="mt-4">
              <Segmented label="trip-mode" value={mode} onChange={(m) => { if (m === "whatif") setWi({ ...trip, id: undefined }); setMode(m); }}
                options={[{ value: "list", label: T.t("fromList") }, { value: "whatif", label: T.t("whatIf") }]} />
            </div>
            {mode === "list" ? (
              <div className="scroll-none mt-4 max-h-[260px] space-y-1.5 overflow-y-auto lg:max-h-[520px]">
                {trips.slice(0, 80).map((x) => (
                  <button key={x.id} onClick={() => setTripId(x.id)}
                    className={`block w-full rounded-xl px-4 py-2.5 text-left transition-colors ${x.id === trip.id ? "bg-violet-soft" : "bg-[#FAFAFB] hover:bg-[#F4F4F7]"}`}>
                    <span className="block text-[14px] font-medium">{x.id}</span>
                    <span className="text-[13px] text-muted">{x.model}, {T.fmt(x.pay)} т, {T.fmt(x.dist, 1)} км</span>
                  </button>
                ))}
              </div>
            ) : (
              <div className="mt-5 space-y-4">
                {slider("pay", T.t("payload"))}
                {slider("dist", T.t("distance"))}
                {slider("grade", T.t("grade"))}
                {slider("ql", T.t("ql"))}
                {slider("qu", T.t("qu"))}
                {slider("sh", T.t("sh"))}
                {chips("surf", T.t("surface"), meta.trip_options.surfaces, (o) => cap(T.value(o)))}
                {chips("weather", T.t("weather"), meta.trip_options.weathers, (o) => cap(T.value(o)))}
                {chips("model", T.t("model"), meta.trip_options.models, (o) => o)}
              </div>
            )}
          </Card>
        </div>

        <div className="flex flex-col gap-4">
          <div className="grid grid-cols-2 gap-4 md:grid-cols-3">
            <Card className="relative overflow-hidden !bg-lime text-center">
              <svg className="absolute inset-x-0 top-0 h-[70px] w-full" viewBox="0 0 200 70" preserveAspectRatio="none" aria-hidden>
                <path d="M0 0h200v36c-32 20-62-14-102 4S30 56 0 38z" fill="#fff" fillOpacity=".45" />
              </svg>
              <Timer className="relative mx-auto mt-6" size={36} strokeWidth={1.6} />
              <motion.div key={fc?.minutes.toFixed(1)} initial={{ opacity: 0.4 }} animate={{ opacity: 1 }}
                className="relative mt-5 text-[32px] font-medium leading-none sm:text-[40px] tracking-[-0.03em]">{fc ? T.fmt(fc.minutes) : "—"}</motion.div>
              <div className="relative mt-2 text-[14px] text-lime-deep">{T.t("forecast")}, {T.t("min")}</div>
              {fc && <div className="relative mt-1.5 text-[13px] text-lime-deep/80">{T.fmt(fc.lo)}–{T.fmt(fc.hi)} {T.t("min")} {T.t("range")}</div>}
            </Card>
            <Card>
              <div className="flex items-center justify-between"><h2 className="h-card">{T.t("typical")}</h2><GaugeIcon size={20} className="text-muted" /></div>
              <div className="mt-5 text-[38px] font-medium leading-none tracking-[-0.04em] sm:text-[52px]">{fc ? T.fmt(fc.base) : "—"} <span className="text-[18px] text-muted">{T.t("min")}</span></div>
              <span className={`mt-4 inline-flex rounded-[10px] px-3 py-1 text-[14px] font-medium ${delta >= 0 ? "bg-violet-soft text-violet-deep" : "bg-[#E3F5DC] text-lime-deep"}`}>
                {delta >= 0 ? "+" : "−"}{T.fmt(Math.abs(delta), 1)} {T.t("min")} {T.t("vsTypical")}
              </span>
            </Card>
            <Card className="col-span-2 md:col-span-1">
              <h2 className="h-card">{T.t("mae")}</h2>
              <div className="mt-5 text-[38px] font-medium leading-none tracking-[-0.04em] sm:text-[52px]">{T.fmt(meta.metrics.mae, 2)} <span className="text-[18px] text-muted">{T.t("min")}</span></div>
              <div className="mt-4 text-[14px] text-muted">{T.t("maeUnit")}, baseline {T.fmt(meta.metrics.mae_base, 2)}</div>
            </Card>
          </div>
          <div className="grid flex-1 grid-cols-1 gap-4 2xl:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)]">
            <Card>
              <div className="flex items-center justify-between gap-3">
                <h2 className="h-card">{T.t("build")}</h2>
                <span className="text-[13px] text-muted">{trip.model}, {T.fmt(trip.pay)} т, {T.fmt(trip.dist, 1)} км</span>
              </div>
          <div className="scroll-none -mx-2 mt-4 overflow-x-auto px-2"><div className="h-[300px] min-w-[620px] sm:h-[360px]">
            <ResponsiveContainer>
              <BarChart data={waterfall} margin={{ top: 28, right: 8, left: 0, bottom: 8 }} barCategoryGap="22%">
                <XAxis dataKey="name" tickLine={false} axisLine={false} interval={0} height={48}
                  tick={({ x, y, payload }) => <WrapTick x={x} y={y} text={String(payload.value)} />} />
                <YAxis hide allowDataOverflow domain={[floor, (max: number) => max * 1.06]} />
                <RBar dataKey="low" stackId="w" fill="transparent" isAnimationActive={false} />
                <RBar dataKey="size" stackId="w" radius={[8, 8, 8, 8]} animationDuration={500}>
                  {waterfall.map((d) => <Cell key={d.name} fill={d.kind === "rel" ? (d.v >= 0 ? "#A285F4" : "#86CC75") : "#15171C"} />)}
                  <LabelList dataKey="label" position="top" style={{ fill: "#15171C", fontSize: 13, fontWeight: 500 }} />
                </RBar>
              </BarChart>
            </ResponsiveContainer>
          </div></div>
            </Card>
            <Card className="flex-1">
              <div className="flex items-center justify-between"><h2 className="h-card">{T.t("factors")}</h2><Pill color="#F5C163">{cap(T.value(trip.weather))}</Pill></div>
              <div className="mt-4 space-y-3.5">
                {shown.map(([g, v]) => (
                  <div key={g}>
                    <div className="flex justify-between text-[14.5px]"><span>{T.tripFactor(g, trip)}</span>
                      <span className="text-muted">{v >= 0 ? "+" : "−"}{T.fmt(Math.abs(v), 1)} {T.t("min")}</span></div>
                    <Bar className="mt-1.5 h-[5px]" value={Math.abs(v) / top} color={v >= 0 ? "#A285F4" : "#86CC75"} />
                  </div>
                ))}
              </div>
            </Card>
          </div>
        </div>
      </section>
    </div>
  );
}

function WrapTick({ x, y, text }: { x: number; y: number; text: string }) {
  const words = text.split(" ");
  const lines: string[] = [];
  let cur = "";
  for (const w of words) {
    if ((cur + " " + w).trim().length > 10 && cur) { lines.push(cur); cur = w; } else cur = (cur + " " + w).trim();
  }
  lines.push(cur);
  return (
    <text x={x} y={y + 14} textAnchor="middle" fontSize={11.5} fill="#5E626C">
      {lines.slice(0, 3).map((l, i) => <tspan key={i} x={x} dy={i ? 14 : 0}>{l}</tspan>)}
    </text>
  );
}
