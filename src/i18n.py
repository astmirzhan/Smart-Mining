"""RU / KZ strings: cause names, value names, factor phrases and UI labels.

Every number in a phrase comes from the data row or the model; templates only add words.
"""

LANGS = ["ru", "kz"]

CAUSES = {
    "queue_load": {"ru": "очередь на погрузку", "kz": "тиеу кезегі"},
    "queue_unload": {"ru": "очередь на разгрузку", "kz": "түсіру кезегі"},
    "excavator_move": {"ru": "перестановка экскаватора", "kz": "экскаватордың орын ауыстыруы"},
    "breakdown": {"ru": "поломка", "kz": "техникалық ақау"},
    "refuel": {"ru": "заправка", "kz": "жанармай құю"},
    "shift_change": {"ru": "пересменка", "kz": "ауысым ауысуы"},
    "weather": {"ru": "погода", "kz": "ауа райы"},
    "blasting": {"ru": "взрывные работы", "kz": "жарылыс жұмыстары"},
    "no_reason": {"ru": "без технологической причины", "kz": "технологиялық себепсіз"},
}

# Substring of a raw category value -> display name. Unknown values are shown as is.
VALUES = [
    ("rough", {"ru": "неровный щебень", "kz": "тегіс емес қиыршық тас"}),
    ("compacted", {"ru": "уплотнённый щебень", "kz": "тығыздалған қиыршық тас"}),
    ("excav", {"ru": "у экскаватора", "kz": "экскаватор жанында"}),
    ("shovel", {"ru": "у экскаватора", "kz": "экскаватор жанында"}),
    ("crush", {"ru": "у дробилки", "kz": "ұсатқыш жанында"}),
    ("dump", {"ru": "на отвале", "kz": "үйіндіде"}),
    ("waste", {"ru": "на отвале", "kz": "үйіндіде"}),
    ("road", {"ru": "на дороге", "kz": "жолда"}),
    ("haul", {"ru": "на дороге", "kz": "жолда"}),
    ("fuel", {"ru": "на заправке", "kz": "жанармай бекетінде"}),
    ("park", {"ru": "на парковке", "kz": "тұрақта"}),
    ("clear", {"ru": "ясно", "kz": "ашық"}),
    ("sun", {"ru": "ясно", "kz": "ашық"}),
    ("rain", {"ru": "дождь", "kz": "жаңбыр"}),
    ("fog", {"ru": "туман", "kz": "тұман"}),
    ("dust", {"ru": "пыль", "kz": "шаң"}),
    ("snow", {"ru": "снег", "kz": "қар"}),
    ("wind", {"ru": "ветер", "kz": "жел"}),
    ("asphalt", {"ru": "асфальт", "kz": "асфальт"}),
    ("concrete", {"ru": "бетон", "kz": "бетон"}),
    ("gravel", {"ru": "щебень", "kz": "қиыршық тас"}),
    ("dirt", {"ru": "грунт", "kz": "топырақ"}),
    ("soil", {"ru": "грунт", "kz": "топырақ"}),
    ("mud", {"ru": "грязь", "kz": "балшық"}),
    ("day", {"ru": "дневная", "kz": "күндізгі"}),
    ("night", {"ru": "ночная", "kz": "түнгі"}),
]


def value(raw, lang: str) -> str:
    low = str(raw).lower()
    for token, names in VALUES:
        if token in low:
            return names[lang]
    return str(raw)


def cause(code: str, lang: str) -> str:
    return CAUSES.get(code, {}).get(lang, code)


def _n(x, digits=0):
    x = float(x)
    return f"{x:.{digits}f}" if digits else f"{round(x):d}"


# Stop factor phrases. Each gets the normalized data row.
STOP_FACTORS = {
    "location": lambda r, l: {"ru": f"остановка {value(r['location_type'], 'ru')}",
                              "kz": f"{value(r['location_type'], 'kz')} тоқтады"}[l],
    "engine": lambda r, l: ({"ru": "двигатель работал", "kz": "қозғалтқыш қосулы болды"}
                            if r["engine_on"] else
                            {"ru": "двигатель заглушен", "kz": "қозғалтқыш сөндірулі болды"})[l],
    "queue": lambda r, l: ({"ru": "очереди впереди не было", "kz": "алда кезек болмады"}
                           if float(r["queue_ahead"]) == 0 else
                           {"ru": f"впереди в очереди {_n(r['queue_ahead'])} самосв.",
                            "kz": f"алда кезекте {_n(r['queue_ahead'])} самосвал болды"})[l],
    "duration": lambda r, l: {"ru": f"стоял {_n(r['duration_min'])} мин",
                              "kz": f"{_n(r['duration_min'])} минут тұрды"}[l],
    "speed": lambda r, l: {"ru": f"скорость перед остановкой {_n(r['speed_before'])} км/ч",
                           "kz": f"тоқтар алдындағы жылдамдық {_n(r['speed_before'])} км/сағ"}[l],
    "weather": lambda r, l: {"ru": f"погода: {value(r['weather'], 'ru')}",
                             "kz": f"ауа райы: {value(r['weather'], 'kz')}"}[l],
    "blasting": lambda r, l: ({"ru": "рядом шли взрывные работы", "kz": "жақын маңда жарылыс жұмыстары жүрді"}
                              if r["blasting_nearby"] else
                              {"ru": "взрывных работ рядом не было", "kz": "жақын маңда жарылыс жұмыстары болмады"})[l],
    "shift_time": lambda r, l: _shift_phrase(r, l),
    "schedule": lambda r, l: ({"ru": "начало ровно по графику", "kz": "дәл кесте бойынша басталды"}
                              if int(r.get("on_minute", 0)) else
                              {"ru": "начало не по графику", "kz": "кестеден тыс басталды"})[l],
    "prev_stop": lambda r, l: ({"ru": "первая остановка самосвала в данных", "kz": "самосвалдың алғашқы тоқтауы"}
                               if r.get("since_prev_stop") != r.get("since_prev_stop") else
                               {"ru": f"с прошлой остановки {_n(r['since_prev_stop'])} мин",
                                "kz": f"алдыңғы тоқтаудан бері {_n(r['since_prev_stop'])} минут"})[l],
    "since_fuel": lambda r, l: ({"ru": "заправок раньше не было", "kz": "бұрын жанармай құйылмаған"}
                                if r.get("since_fuel_stop") != r.get("since_fuel_stop") else
                                {"ru": f"с прошлой заправки {_n(float(r['since_fuel_stop']) / 60, 1)} ч",
                                 "kz": f"соңғы жанармай құйғаннан бері {_n(float(r['since_fuel_stop']) / 60, 1)} сағат"})[l],
    "concurrency": lambda r, l: {"ru": f"одновременно стояли ещё {_n(r.get('conc_all', 0))} самосв.",
                                 "kz": f"бір мезгілде тағы {_n(r.get('conc_all', 0))} самосвал тұрды"}[l],
}


def _shift_phrase(r, lang):
    m = r.get("min_to_shift_boundary")
    if m is None or m != m:
        return {"ru": "время смены", "kz": "ауысым уақыты"}[lang]
    m = float(m)
    if m < 0:
        return {"ru": f"до пересменки {_n(-m)} мин", "kz": f"ауысым ауысуына {_n(-m)} минут қалды"}[lang]
    return {"ru": f"через {_n(m)} мин после пересменки", "kz": f"ауысым ауысқаннан кейін {_n(m)} минут"}[lang]


TRIP_FACTORS = {
    "distance": lambda r, l: {"ru": f"расстояние {_n(r['distance_km'], 1)} км",
                              "kz": f"қашықтық {_n(r['distance_km'], 1)} км"}[l],
    "payload": lambda r, l: {"ru": f"груз {_n(r['payload_t'])} т", "kz": f"жүк {_n(r['payload_t'])} т"}[l],
    "grade": lambda r, l: {"ru": f"уклон {_n(r['grade_pct'], 1)}%", "kz": f"көлбеу {_n(r['grade_pct'], 1)}%"}[l],
    "surface": lambda r, l: {"ru": f"покрытие: {value(r['road_surface'], 'ru')}",
                             "kz": f"жол жабыны: {value(r['road_surface'], 'kz')}"}[l],
    "weather": lambda r, l: {"ru": f"погода: {value(r['weather'], 'ru')}",
                             "kz": f"ауа райы: {value(r['weather'], 'kz')}"}[l],
    "queue_load": lambda r, l: {"ru": f"очередь на погрузке {_n(r['queue_load'])}",
                                "kz": f"тиеудегі кезек {_n(r['queue_load'])}"}[l],
    "queue_unload": lambda r, l: {"ru": f"очередь на разгрузке {_n(r['queue_unload'])}",
                                  "kz": f"түсірудегі кезек {_n(r['queue_unload'])}"}[l],
    "truck_model": lambda r, l: {"ru": f"модель {r.get('truck_model', '')}", "kz": f"модель {r.get('truck_model', '')}"}[l],
    "shift_hour": lambda r, l: {"ru": f"{_n(float(r.get('shift_hour', 0)) + 1)}-й час смены",
                                "kz": f"ауысымның {_n(float(r.get('shift_hour', 0)) + 1)}-сағаты"}[l],
}

UI = {
    "title": {"ru": "Smart Mining · диспетчер", "kz": "Smart Mining · диспетчер"},
    "tab_stops": {"ru": "Остановки", "kz": "Тоқтаулар"},
    "tab_trips": {"ru": "Рейсы", "kz": "Рейстер"},
    "tab_shift": {"ru": "Сводка смены", "kz": "Ауысым қорытындысы"},
    "shift": {"ru": "Смена", "kz": "Ауысым"},
    "truck": {"ru": "Самосвал", "kz": "Самосвал"},
    "place": {"ru": "Место", "kz": "Орын"},
    "time": {"ru": "Начало", "kz": "Басталуы"},
    "duration": {"ru": "Мин", "kz": "Мин"},
    "cause": {"ru": "Причина", "kz": "Себебі"},
    "confidence": {"ru": "Уверенность", "kz": "Сенімділік"},
    "why": {"ru": "Почему", "kz": "Неліктен"},
    "pick_stop": {"ru": "Выберите остановку в таблице", "kz": "Кестеден тоқтауды таңдаңыз"},
    "trip_pick": {"ru": "Рейс", "kz": "Рейс"},
    "mode_list": {"ru": "Из списка", "kz": "Тізімнен"},
    "mode_whatif": {"ru": "Что если", "kz": "Егер…"},
    "forecast": {"ru": "Прогноз цикла", "kz": "Цикл болжамы"},
    "minutes": {"ru": "мин", "kz": "мин"},
    "base": {"ru": "Обычный рейс", "kz": "Әдеттегі рейс"},
    "payload": {"ru": "Груз, т", "kz": "Жүк, т"},
    "distance": {"ru": "Расстояние, км", "kz": "Қашықтық, км"},
    "grade": {"ru": "Уклон, %", "kz": "Көлбеу, %"},
    "surface": {"ru": "Покрытие", "kz": "Жол жабыны"},
    "weather": {"ru": "Погода", "kz": "Ауа райы"},
    "queue_load": {"ru": "Очередь на погрузке", "kz": "Тиеудегі кезек"},
    "queue_unload": {"ru": "Очередь на разгрузке", "kz": "Түсірудегі кезек"},
    "model": {"ru": "Модель самосвала", "kz": "Самосвал моделі"},
    "shift_hour": {"ru": "Час смены", "kz": "Ауысым сағаты"},
    "idle_by_cause": {"ru": "Минуты простоя по причинам", "kz": "Себептер бойынша тоқтау минуттары"},
    "top_trucks": {"ru": "Самосвалы с наибольшими потерями", "kz": "Ең көп уақыт жоғалтқан самосвалдар"},
    "total_idle": {"ru": "Всего простоя", "kz": "Барлық тоқтау"},
    "stops_count": {"ru": "Остановок", "kz": "Тоқтау саны"},
    "no_models": {"ru": "Модели не найдены. Запустите make train.", "kz": "Модельдер табылмады. make train іске қосыңыз."},
    "all": {"ru": "Все", "kz": "Барлығы"},
    "minutes_col": {"ru": "Минуты", "kz": "Минуттар"},
    "confidence_gauge": {"ru": "Уверенность модели", "kz": "Модель сенімділігі"},
    "idle_shift": {"ru": "Простой за смену", "kz": "Ауысымдағы тоқтау"},
    "idle_by_hour": {"ru": "Простой по часам смены", "kz": "Ауысым сағаттары бойынша тоқтау"},
    "model_quality": {"ru": "Качество модели", "kz": "Модель сапасы"},
    "dispatcher": {"ru": "Диспетчер", "kz": "Диспетчер"},
    "stops_word": {"ru": "остановок", "kz": "тоқтау"},
    "main_cause": {"ru": "Главная причина", "kz": "Басты себеп"},
    "hour_of_shift": {"ru": "Час смены", "kz": "Ауысым сағаты"},
    "vs_baseline": {"ru": "baseline", "kz": "baseline"},
    "per_class": {"ru": "F1 по причинам", "kz": "Себептер бойынша F1"},
    "factors": {"ru": "Вклад факторов, мин", "kz": "Факторлардың үлесі, мин"},
    "inputs": {"ru": "Параметры рейса", "kz": "Рейс параметрлері"},
}


def ui(key: str, lang: str) -> str:
    return UI[key][lang]


def stop_sentence(cause_code, conf, phrases, lang) -> str:
    head = {"ru": "Причина", "kz": "Себебі"}[lang]
    body = ", ".join(phrases)
    return f"{head}: {cause(cause_code, lang)} ({round(conf * 100)}%). {body[:1].upper() + body[1:]}."


def trip_sentence(minutes, ups, downs, lang) -> str:
    s = {"ru": f"Прогноз цикла: {round(minutes)} мин.", "kz": f"Цикл болжамы: {round(minutes)} мин."}[lang]
    if ups:
        s += {"ru": " Больше всего добавляют: ", "kz": " Ең көп қосатындар: "}[lang] + ", ".join(ups) + "."
    if downs:
        s += {"ru": " Сокращают: ", "kz": " Азайтатындар: "}[lang] + ", ".join(downs) + "."
    return s


def what_to_change(top_cause, minutes, share, lang) -> str:
    name = cause(top_cause, lang)
    return {
        "ru": f"Больше всего теряем на причине «{name}»: {round(minutes)} мин ({round(share * 100)}% простоя).",
        "kz": f"Ең көп уақыт «{name}» себебінен жоғалады: {round(minutes)} мин (тоқтаудың {round(share * 100)}%).",
    }[lang]
