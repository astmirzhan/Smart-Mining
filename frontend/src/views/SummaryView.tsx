import { motion } from "framer-motion";
import { Download, TrendingUp } from "lucide-react";
import { useEffect, useState } from "react";
import { api, type Insights, type Meta } from "../lib/api";
import { cap, COLORS, shiftLabel, useT } from "../lib/i18n";
import { Bar, Card } from "../components/ui";

interface Props {
  meta: Meta;
  shift: string;
  onShift: (s: string) => void;
}

export function SummaryView({ meta, shift, onShift }: Props) {
  const T = useT();
  const [ins, setIns] = useState<Insights | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    setIns(null);
    api.insights(shift).then(setIns).catch(() => setError(true));
  }, [shift]);

  if (error) return <div className="py-32 text-center text-muted">{T.t("error")}</div>;
  if (!ins) return <div className="py-32 text-center text-muted">{T.t("loading")}</div>;

  const maxLever = Math.max(...ins.levers.map((a) => a.hours));
  const maxLoss = Math.max(...ins.losses.map((a) => a.hours), 1);
  const kpis: [string, string][] = [
    [T.fmt(ins.idle_hours), T.t("idleH")],
    [T.fmt(ins.stops), T.t("stopsCount").toLowerCase()],
    [T.fmt(ins.trucks), T.t("trucksN")],
    [T.fmt(ins.trips_est), T.t("tripsEst")],
  ];

  return (
    <div className="space-y-4">
      <Card className="relative overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <select value={shift} onChange={(e) => onShift(e.target.value)} aria-label={T.t("shift")}
            className="rounded-xl bg-[#F2F2F5] px-3 py-2 text-[14px] outline-none">
            {meta.shifts.map((s) => <option key={s} value={s}>{T.t("shift")} {shiftLabel(s)}</option>)}
          </select>
          <a href={`/api/report?shift=${encodeURIComponent(shift)}&lang=${T.lang}`}
            className="inline-flex items-center gap-2 rounded-xl bg-ink px-4 py-2 text-[14px] font-medium text-white transition-opacity hover:opacity-85">
            <Download size={16} strokeWidth={2} /> {T.t("report")}
          </a>
        </div>
        <p className="mt-5 max-w-[60ch] text-balance text-[21px] font-medium leading-snug tracking-[-0.02em] sm:text-[27px]">
          {ins.headline[T.lang]}
        </p>
        <div className="mt-6 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
          {kpis.map(([v, label]) => (
            <div key={label} className="rounded-2xl bg-[#F4F4F7] px-4 py-3">
              <div className="text-[24px] font-medium tracking-[-0.03em]">{v}</div>
              <div className="text-[14px] text-muted">{label}</div>
            </div>
          ))}
        </div>
      </Card>

      <section className="grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
        <Card>
          <div className="flex items-center justify-between gap-3">
            <h2 className="h-card">{T.t("reserve")}</h2>
            <span className="text-[14px] text-muted">{T.t("perShift")}</span>
          </div>
          <ul className="mt-4 space-y-3">
            {ins.levers.map((a, i) => (
              <motion.li key={a.key} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.06 }}
                className={`rounded-2xl p-4 ${i === 0 ? "bg-[#F1ECFE]" : "bg-[#F7F7F9]"}`}>
                <div className="flex items-start justify-between gap-4">
                  <span className="text-[16px] font-medium leading-snug sm:text-[17px]">{a.title[T.lang]}</span>
                  <span className="whitespace-nowrap text-[22px] font-medium tracking-[-0.03em]">≈ {T.fmt(a.hours)} {T.t("h")}</span>
                </div>
                <div className="mt-2 flex items-center gap-2 text-[14px] text-violet-deep">
                  <TrendingUp size={15} strokeWidth={2} /> +{T.fmt((a.trips_gain ?? 0) * 100, 1)}% {T.t("tripsWord")}
                  <span className="text-muted">· −{T.fmt(a.per_trip ?? 0, 1)} {T.t("min")} / {T.t("tripOne")}</span>
                </div>
                <Bar value={a.hours / maxLever} color={i === 0 ? "#A285F4" : "#C7AEF8"} className="mt-3 h-1.5" />
              </motion.li>
            ))}
          </ul>
        </Card>

        <Card>
          <h2 className="h-card">{T.t("losses")}</h2>
          <div className="mt-4 flex h-3 overflow-hidden rounded-full" role="img" aria-label={T.t("causes")}>
            {ins.by_cause.map((c) => (
              <div key={c.cause} style={{ width: `${c.share * 100}%`, background: COLORS[c.cause] }} title={`${T.cause(c.cause)}: ${T.fmt(c.hours, 1)} ${T.t("h")}`} />
            ))}
          </div>
          <ul className="mt-3 flex flex-wrap gap-x-4 gap-y-1.5 text-[13px] text-muted">
            {ins.by_cause.slice(0, 5).map((c) => (
              <li key={c.cause} className="flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full" style={{ background: COLORS[c.cause] }} />
                {cap(T.cause(c.cause))} {T.fmt(c.share * 100)}%
              </li>
            ))}
          </ul>
          <ul className="mt-5 space-y-3.5">
            {ins.losses.map((a) => (
              <li key={a.key}>
                <div className="flex items-baseline justify-between gap-3">
                  <span className="text-[15px] font-medium">{a.title[T.lang]}</span>
                  <span className="whitespace-nowrap text-[15px]">{T.fmt(a.hours)} {T.t("h")}</span>
                </div>
                <div className="mb-1.5 text-[13px] text-muted">{a.detail[T.lang]}</div>
                <Bar value={a.hours / maxLoss} color={COLORS[a.key] ?? "#CED1D8"} />
              </li>
            ))}
          </ul>
          <div className="mt-5 border-t border-[#EEEEF3] pt-4">
            <div className="mb-2 text-[14px] text-muted">{T.t("topTrucks")}</div>
            <div className="flex flex-wrap gap-2">
              {ins.top_trucks.map((t) => (
                <span key={t.truck} className="rounded-xl bg-[#F4F4F7] px-3 py-1.5 text-[14px]">
                  {t.truck} <span className="text-muted">{T.fmt(t.hours, 1)} {T.t("h")}</span>
                </span>
              ))}
            </div>
          </div>
        </Card>
      </section>
    </div>
  );
}
