import { motion } from "framer-motion";
import { ClipboardList, LayoutGrid, Pickaxe, Route } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { api, type Lang, type Meta, type Stop, type Trip } from "./lib/api";
import { I18n, makeT, shiftLabel } from "./lib/i18n";
import { StopsView } from "./views/StopsView";
import { SummaryView } from "./views/SummaryView";
import { TripsView } from "./views/TripsView";

type View = "stops" | "trips" | "summary";
const VIEWS: View[] = ["stops", "trips", "summary"];
const params = new URLSearchParams(location.search);

export default function App() {
  const [lang, setLang] = useState<Lang>(params.get("lang") === "kz" ? "kz" : "ru");
  const [view, setView] = useState<View>(VIEWS.find((v) => v === params.get("tab")) ?? "stops");
  const [meta, setMeta] = useState<Meta | null>(null);
  const [shift, setShift] = useState<string | null>(null);
  const [stops, setStops] = useState<Stop[] | null>(null);
  const [trips, setTrips] = useState<Trip[] | null>(null);
  const [error, setError] = useState(false);
  const [stopsGroup, setStopsGroup] = useState("all");
  const T = useMemo(() => makeT(lang, meta), [lang, meta]);

  useEffect(() => {
    api.meta().then((m) => { setMeta(m); setShift(m.shifts[0]); }).catch(() => setError(true));
    api.trips().then(setTrips).catch(() => setError(true));
  }, []);
  useEffect(() => {
    if (shift) api.stops(shift).then(setStops).catch(() => setError(true));
  }, [shift]);
  useEffect(() => {
    const url = new URL(location.href);
    url.searchParams.set("tab", view);
    url.searchParams.set("lang", lang);
    history.replaceState(null, "", url);
    document.documentElement.lang = lang === "kz" ? "kk" : "ru";
  }, [view, lang]);

  const nav: { v: View; icon: typeof LayoutGrid }[] = [
    { v: "stops", icon: LayoutGrid },
    { v: "trips", icon: Route },
    { v: "summary", icon: ClipboardList },
  ];

  return (
    <I18n.Provider value={T}>
      <div className="mx-auto min-h-screen max-w-[1480px] overflow-hidden bg-frame px-4 pb-6 pt-4 sm:my-6 sm:min-h-0 sm:w-[calc(100%-32px)] sm:rounded-[34px] sm:px-7 sm:pb-7 sm:pt-6 sm:shadow-[0_30px_80px_-40px_rgba(21,23,28,.35)]"
        style={{ background: "radial-gradient(1100px 520px at 50% 24%, #F8F8FA 0%, #EDEEF1 70%)" }}>
        <header className="mb-5 grid grid-cols-[1fr_auto] items-center gap-3 sm:mb-6 lg:grid-cols-[1fr_auto_1fr] lg:gap-4">
          <div className="flex items-center gap-2.5 text-[21px] font-semibold tracking-[-0.03em] sm:gap-3 sm:text-[26px]">
            <svg width="38" height="38" viewBox="0 0 38 38" aria-hidden><rect x="3" y="3" width="32" height="32" rx="11" fill="none" stroke="#15171C" strokeWidth="4.5" /><path d="M12 25 L19 13 L26 25 Z" fill="#A285F4" /></svg>
            Smart Mining.
          </div>
          <nav className="order-last col-span-2 flex gap-2.5 lg:order-none lg:col-span-1">
            {nav.map(({ v, icon: Icon }) => (
              <button key={v} onClick={() => { setStopsGroup("all"); setView(v); }} aria-label={T.t(v)} title={T.t(v)}
                className={`relative flex h-[48px] flex-1 items-center justify-center gap-2.5 rounded-2xl px-4 transition-colors sm:h-[52px] lg:flex-none ${view === v ? "text-ink" : "bg-white/55 text-muted hover:bg-white/85 hover:text-ink"}`}>
                {view === v && <motion.span layoutId="nav" className="absolute inset-0 rounded-2xl bg-white shadow-[0_8px_22px_-14px_rgba(21,23,28,.35)]" transition={{ type: "spring", stiffness: 450, damping: 38 }} />}
                <Icon className="relative" size={21} strokeWidth={1.8} />
                <span className={`relative pr-1 text-[16px] sm:text-[17px] ${view === v ? "" : "lg:hidden"}`}>{T.t(v)}</span>
              </button>
            ))}
          </nav>
          <div className="flex items-center justify-end gap-3.5">
            <div className="flex rounded-2xl bg-white/55 p-1">
              {(["ru", "kz"] as Lang[]).map((l) => (
                <button key={l} onClick={() => setLang(l)}
                  className={`rounded-xl px-3.5 py-1.5 text-[14px] font-medium transition-colors ${lang === l ? "bg-white text-ink" : "text-muted hover:text-ink"}`}>{l.toUpperCase()}</button>
              ))}
            </div>
            <span className="hidden h-[52px] w-[52px] place-items-center rounded-2xl bg-white md:grid"><Pickaxe size={22} strokeWidth={1.7} /></span>
            <div className="hidden leading-tight md:block">
              <div className="text-[17px] font-medium">{T.t("dispatcher")}</div>
              <div className="text-[14px] text-muted">{shift ? `${T.t("shift")} ${shiftLabel(shift)}` : ""}</div>
            </div>
          </div>
        </header>

        {error ? (
          <div className="py-32 text-center text-muted">{T.t("error")}</div>
        ) : !meta || !stops || !trips || !shift ? (
          <div className="py-32 text-center text-muted">{T.t("loading")}</div>
        ) : view === "stops" ? (
          <StopsView key={stopsGroup} meta={meta} stops={stops} shift={shift} initialGroup={stopsGroup}
            onShift={(s) => { setStops(null); setShift(s); }} />
        ) : view === "trips" ? (
          <TripsView meta={meta} trips={trips} />
        ) : (
          <SummaryView meta={meta} shift={shift} onShift={(s) => { setStops(null); setShift(s); }}
            onReview={() => { setStopsGroup("review"); setView("stops"); }} />
        )}
      </div>
    </I18n.Provider>
  );
}
