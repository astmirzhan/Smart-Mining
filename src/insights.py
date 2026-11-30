"""Shift summary for a mine manager: where time was lost and what to change.

Two sources, both from the trained models:
- losses: stop minutes of the shift grouped by the predicted cause;
- savings: "what if" runs of the trip model over all test trips (one truck less in a
  queue, compacted road instead of rough gravel), turned into hours per shift.
"""
from functools import lru_cache
from html import escape

import pandas as pd

from . import data, i18n, inference, modeling

SHIFT_MIN = 12 * 60


def _num(x: float, digits: int = 1) -> str:
    s = f"{x:.{digits}f}" if digits else f"{round(x):d}"
    return s.replace(".", ",")


@lru_cache(maxsize=1)
def trip_effects() -> dict:
    """Average cycle change per trip for each lever, minutes (positive = faster)."""
    art = modeling.load("trips")
    df = data.load_trips("test")

    def mean_cycle(d: pd.DataFrame) -> float:
        return float(inference.trip_predict(art, d, inference.trip_matrix(art, d)).mean())

    base = mean_cycle(df)
    rough = df["road_surface"].astype(str) != "compacted_gravel"
    out = {"cycle": base, "rough_share": float(rough.mean())}
    for col in ("queue_load", "queue_unload"):
        d = df.copy()
        d[col] = (d[col] - 1).clip(lower=0)
        out[col] = base - mean_cycle(d)
    d = df.copy()
    d.loc[rough, "road_surface"] = "compacted_gravel"
    out["surface"] = base - mean_cycle(d)
    out["surface_per_rough_trip"] = out["surface"] / max(out["rough_share"], 1e-9)
    return out


def _stops_ru(n: int) -> str:
    form = "остановка" if n % 10 == 1 and n % 100 != 11 else (
        "остановки" if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else "остановок")
    return f"{n} {form}"


def _text(ru: str, kz: str) -> dict:
    return {"ru": ru, "kz": kz}


def shift_insights(stops: list[dict]) -> dict:
    """Summary of one shift from the demo stop rows (predicted causes)."""
    df = pd.DataFrame(stops)
    trucks = int(df["truck"].nunique())
    idle_min = float(df["dur"].sum())
    by_cause = df.groupby("cause")["dur"].agg(["sum", "count"]).sort_values("sum", ascending=False)
    hours = {c: float(r["sum"]) / 60 for c, r in by_cause.iterrows()}
    counts = {c: int(r["count"]) for c, r in by_cause.iterrows()}

    eff = trip_effects()
    work_min = max(trucks * SHIFT_MIN - idle_min, 0.0)
    trips_shift = work_min / eff["cycle"]

    actions = []

    def lever(key, title, effect_min, extra):
        saved_h = effect_min * trips_shift / 60
        gain = eff["cycle"] / (eff["cycle"] - effect_min) - 1
        actions.append({
            "key": key, "kind": "saving", "hours": saved_h, "per_trip": effect_min, "trips_gain": gain,
            "title": title,
            "detail": _text(
                f"рейс короче на {_num(effect_min)} мин, рейсов за смену +{_num(gain * 100)}%, ≈ {_num(saved_h, 0)} ч{extra['ru']}",
                f"рейс {_num(effect_min)} минутқа қысқа, ауысымдағы рейстер +{_num(gain * 100)}%, ≈ {_num(saved_h, 0)} сағат{extra['kz']}",
            ),
        })

    lever("queue_load", _text("Сократить очередь у экскаваторов на 1 самосвал", "Экскаватор алдындағы кезекті 1 самосвалға азайту"),
          eff["queue_load"], _text(f"; в очереди на погрузку стояли {_num(hours.get('queue_load', 0), 0)} ч",
                                   f"; тиеу кезегінде {_num(hours.get('queue_load', 0), 0)} сағат тұрды"))
    lever("queue_unload", _text("Сократить очередь на разгрузке на 1 самосвал", "Түсірудегі кезекті 1 самосвалға азайту"),
          eff["queue_unload"], _text(f"; у дробилки и отвала стояли {_num(hours.get('queue_unload', 0), 0)} ч",
                                     f"; ұнтақтағыш пен үйінді алдында {_num(hours.get('queue_unload', 0), 0)} сағат тұрды"))
    lever("surface", _text("Выровнять дороги из неровного щебня", "Тегіс емес қиыршықтас жолдарды тегістеу"),
          eff["surface"], _text(f"; такое покрытие у {_num(eff['rough_share'] * 100, 0)}% рейсов",
                                f"; мұндай жабын рейстердің {_num(eff['rough_share'] * 100, 0)}%-ында"))

    def loss(cause, title, detail):
        h = hours.get(cause, 0.0)
        if h > 0:
            actions.append({"key": cause, "kind": "loss", "hours": h, "title": title, "detail": detail(h, counts.get(cause, 0))})

    loss("refuel", _text("Заправлять в пересменку", "Жанармайды ауысым ауысқанда құю"),
         lambda h, n: _text(f"заправка в смену заняла {_num(h, 0)} ч, {_stops_ru(n)}",
                            f"ауысым ішінде жанармай құю {_num(h, 0)} сағат алды, {n} тоқтау"))
    loss("no_reason", _text("Разобрать простои без причины с бригадами", "Себепсіз тоқтауларды бригадалармен талдау"),
         lambda h, n: _text(f"{_num(h, 0)} ч без технологической причины, {_stops_ru(n)}",
                            f"технологиялық себепсіз {_num(h, 0)} сағат, {n} тоқтау"))
    top_break = (df[df["cause"] == "breakdown"].groupby("truck")["dur"].sum().sort_values(ascending=False))
    worst = top_break.index[0] if len(top_break) else ""
    loss("breakdown", _text("Проверить технику с частыми поломками", "Жиі бұзылатын техниканы тексеру"),
         lambda h, n: _text(f"поломки {_num(h, 0)} ч, больше всего {worst}",
                            f"ақау {_num(h, 0)} сағат, ең көбі {worst}"))
    loss("excavator_move", _text("Планировать перестановку экскаваторов", "Экскаватор ауыстыруды жоспарлау"),
         lambda h, n: _text(f"самосвалы ждали перестановку {_num(h, 0)} ч",
                            f"самосвалдар ауыстыруды {_num(h, 0)} сағат күтті"))

    levers = sorted((a for a in actions if a["kind"] == "saving"), key=lambda a: -a["hours"])
    losses = sorted((a for a in actions if a["kind"] == "loss"), key=lambda a: -a["hours"])
    top_cause = by_cause.index[0]
    share = hours[top_cause] * 60 / idle_min
    first = levers[0]
    cause_ru, cause_kz = i18n.cause(top_cause, "ru"), i18n.cause(top_cause, "kz")
    headline = _text(
        f"Простой {_num(idle_min / 60, 0)} ч, больше всего: {cause_ru} ({_num(share * 100, 0)}%). "
        f"Главный резерв: {first['title']['ru'][0].lower() + first['title']['ru'][1:]}, ≈ {_num(first['hours'], 0)} ч за смену.",
        f"Тоқтау {_num(idle_min / 60, 0)} сағат, ең көбі: {cause_kz} ({_num(share * 100, 0)}%). "
        f"Басты резерв: {first['title']['kz'][0].lower() + first['title']['kz'][1:]}, ауысымына ≈ {_num(first['hours'], 0)} сағат.",
    )
    by_truck = df.groupby("truck")["dur"].sum().sort_values(ascending=False).head(5)
    return {
        "headline": headline,
        "idle_hours": idle_min / 60, "stops": int(len(df)), "trucks": trucks,
        "trips_est": trips_shift, "cycle": eff["cycle"],
        "by_cause": [{"cause": c, "hours": h, "share": h * 60 / idle_min} for c, h in hours.items()],
        "top_trucks": [{"truck": t, "hours": float(m) / 60} for t, m in by_truck.items()],
        "levers": levers,
        "losses": losses[:3],
    }


REPORT_UI = {
    "title": ("Отчёт по смене", "Ауысым есебі"),
    "shift": ("Смена", "Ауысым"),
    "idle": ("Простой, ч", "Тоқтау, сағат"),
    "stops": ("Остановок", "Тоқтаулар"),
    "trucks": ("Самосвалов", "Самосвалдар"),
    "trips": ("Рейсов, оценка", "Рейстер, бағалау"),
    "actions": ("Что менять", "Не өзгерту керек"),
    "saving": ("резерв, ч", "резерв, сағат"),
    "loss": ("потеряно, ч", "жоғалды, сағат"),
    "causes": ("Причины простоя", "Тоқтау себептері"),
    "cause": ("Причина", "Себеп"),
    "hours": ("Часы", "Сағат"),
    "share": ("Доля", "Үлес"),
    "worst": ("Самосвалы с наибольшим простоем", "Ең көп тұрған самосвалдар"),
    "note": ("Причины определены моделью по данным остановок. Резерв посчитан моделью времени рейса для всех рейсов "
             "и пересчитан на смену; это оценка, а не гарантия.",
             "Себептерді модель тоқтау деректері бойынша анықтады. Резервті рейс уақыты моделі барлық рейстер бойынша "
             "есептеп, ауысымға шаққан; бұл кепілдік емес, бағалау."),
}


def report_html(shift: str, ins: dict, lang: str) -> str:
    i = 1 if lang == "kz" else 0
    u = {k: v[i] for k, v in REPORT_UI.items()}
    e = lambda s: escape(str(s))
    rows_a = "".join(
        f"<tr><td>{e(a['title'][lang])}<div class=m>{e(a['detail'][lang])}</div></td>"
        f"<td class=n>{_num(a['hours'], 0)}</td><td class=m>{u['saving'] if a['kind'] == 'saving' else u['loss']}</td></tr>"
        for a in [*ins["levers"], *ins["losses"]])
    rows_c = "".join(
        f"<tr><td>{e(i18n.cause(c['cause'], lang))}</td><td class=n>{_num(c['hours'])}</td>"
        f"<td class=n>{_num(c['share'] * 100, 0)}%</td></tr>" for c in ins["by_cause"])
    rows_t = "".join(f"<tr><td>{e(t['truck'])}</td><td class=n>{_num(t['hours'])}</td></tr>" for t in ins["top_trucks"])
    kpi = lambda label, val: f"<div class=k><b>{val}</b><span>{label}</span></div>"
    return f"""<!doctype html><html lang="{'kk' if lang == 'kz' else 'ru'}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{u['title']} {e(shift)}</title>
<style>
body{{font:15px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#15171C;background:#fff;max-width:820px;margin:32px auto;padding:0 20px}}
h1{{font-size:26px;margin:0 0 4px;letter-spacing:-.02em}} h2{{font-size:18px;margin:28px 0 8px}}
.lead{{font-size:18px;background:#F3EFFE;border-radius:14px;padding:14px 16px;margin:16px 0}}
.ks{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}} .k{{background:#F4F4F7;border-radius:12px;padding:10px 12px}}
.k b{{display:block;font-size:22px}} .k span,.m{{color:#6B6F7B;font-size:13px}}
table{{width:100%;border-collapse:collapse}} td{{padding:8px 6px;border-bottom:1px solid #ECECF1;vertical-align:top}}
.n{{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}} .note{{color:#6B6F7B;font-size:13px;margin-top:24px}}
@media print{{body{{margin:0}}}}
</style></head><body>
<h1>{u['title']}</h1><div class=m>{u['shift']} {e(shift)}</div>
<div class=lead>{e(ins['headline'][lang])}</div>
<div class=ks>{kpi(u['idle'], _num(ins['idle_hours'], 0))}{kpi(u['stops'], ins['stops'])}{kpi(u['trucks'], ins['trucks'])}{kpi(u['trips'], _num(ins['trips_est'], 0))}</div>
<h2>{u['actions']}</h2><table>{rows_a}</table>
<h2>{u['causes']}</h2><table><tr class=m><td>{u['cause']}</td><td class=n>{u['hours']}</td><td class=n>{u['share']}</td></tr>{rows_c}</table>
<h2>{u['worst']}</h2><table>{rows_t}</table>
<p class=note>{u['note']}</p>
</body></html>"""
