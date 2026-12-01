import { createContext, useContext } from "react";
import type { Lang, Meta, Trip } from "./api";

export const COLORS: Record<string, string> = {
  queue_load: "#A285F4", queue_unload: "#6F9CF2", excavator_move: "#C7AEF8", breakdown: "#EE6F5F",
  refuel: "#F5C163", shift_change: "#A5ABB7", weather: "#5BC0CE", blasting: "#F2934D", no_reason: "#CED1D8",
};

/** Cause groups for the table tabs. */
export const GROUPS: { key: string; causes: string[] }[] = [
  { key: "queues", causes: ["queue_load", "queue_unload", "excavator_move"] },
  { key: "equipment", causes: ["breakdown", "refuel", "shift_change"] },
  { key: "external", causes: ["weather", "blasting"] },
  { key: "other", causes: ["no_reason"] },
];

const UI = {
  summary: ["Сводка", "Қорытынды"],
  stops: ["Остановки", "Тоқтаулар"],
  trips: ["Рейсы", "Рейстер"],
  dispatcher: ["Диспетчер", "Диспетчер"],
  shift: ["Смена", "Ауысым"],
  min: ["мин", "мин"],
  quality: ["Качество модели", "Модель сапасы"],
  confidence: ["Уверенность модели", "Модель сенімділігі"],
  confidenceHint: ["насколько модель уверена в причине", "модель себепке қаншалықты сенімді"],
  idle: ["мин простоя за смену", "ауысымдағы тоқтау, мин"],
  hours: ["Простой по часам", "Сағаттар бойынша тоқтау"],
  peak: ["Пик", "Шың"],
  causes: ["Причины простоя", "Тоқтау себептері"],
  stopsCount: ["Остановок", "Тоқтау саны"],
  mainCause: ["Главная причина", "Басты себеп"],
  all: ["Все", "Барлығы"],
  queues: ["Очереди", "Кезектер"],
  equipment: ["Техника и смена", "Техника мен ауысым"],
  external: ["Погода и взрывы", "Ауа райы мен жарылыс"],
  other: ["Без причины", "Себепсіз"],
  colId: ["ID", "ID"], colTruck: ["Самосвал", "Самосвал"], colPlace: ["Место", "Орын"],
  colTime: ["Начало", "Басталуы"], colMin: ["Мин", "Мин"], colCause: ["Причина", "Себебі"],
  stopsOfTruck: ["остановок за смену", "ауысымдағы тоқтау"],
  showTruck: ["Только этот самосвал", "Тек осы самосвал"],
  showAll: ["Все самосвалы", "Барлық самосвал"],
  params: ["Параметры рейса", "Рейс параметрлері"],
  fromList: ["Из списка", "Тізімнен"], whatIf: ["Что если", "Егер…"],
  payload: ["Груз, т", "Жүк, т"], distance: ["Расстояние, км", "Қашықтық, км"], grade: ["Уклон, %", "Көлбеу, %"],
  ql: ["Очередь на погрузке", "Тиеудегі кезек"], qu: ["Очередь на разгрузке", "Түсірудегі кезек"],
  sh: ["Час смены", "Ауысым сағаты"], surface: ["Покрытие", "Жол жабыны"], weather: ["Погода", "Ауа райы"],
  model: ["Модель", "Модель"],
  forecast: ["Прогноз цикла", "Цикл болжамы"], typical: ["Обычный рейс", "Әдеттегі рейс"],
  vsTypical: ["к обычному рейсу", "әдеттегі рейсқа"], factors: ["Что влияет", "Не әсер етеді"],
  build: ["Из чего складывается прогноз", "Болжам неден құралады"], rest: ["прочее", "басқа"],
  range: ["в 8 из 10 рейсов", "10 рейстің 8-інде"],
  mae: ["Точность прогноза", "Болжам дәлдігі"], maeUnit: ["средняя ошибка", "орташа қате"],
  report: ["Скачать отчёт", "Есепті жүктеу"],
  idleH: ["ч простоя", "сағат тоқтау"], trucksN: ["самосвалов", "самосвал"], tripsEst: ["рейсов, оценка", "рейс, бағалау"],
  reserve: ["Резерв по модели рейсов", "Рейс моделі бойынша резерв"], perShift: ["за смену", "ауысымына"],
  losses: ["Где теряем время", "Уақыт қайда кетеді"], topTrucks: ["Больше всего простоя", "Ең көп тұрғандар"],
  h: ["ч", "сағ"], tripsWord: ["рейсов", "рейс"], tripOne: ["рейс", "рейс"],
  attention: ["Требует внимания", "Назар аударыңыз"],
  longStops: ["долгих остановок", "ұзақ тоқтау"], fromMin: ["от", "кемінде"],
  breakdowns: ["поломок", "ақау"], left: ["осталось проверить", "тексеру қалды"],
  decision: ["Решение диспетчера", "Диспетчер шешімі"],
  correct: ["Верно", "Дұрыс"], fix: ["Исправить", "Түзету"], pickCause: ["Выберите причину", "Себепті таңдаңыз"],
  confirmed: ["Подтверждено", "Расталды"], fixedTo: ["Исправлено", "Түзетілді"], undo: ["Отменить", "Болдырмау"],
  exportCsv: ["Правки, CSV", "Түзетулер, CSV"], checked: ["проверено", "тексерілді"],
  long: ["Долгие", "Ұзақ"],
  byShift: ["Простой по сменам", "Ауысымдар бойынша тоқтау"],
  review: ["Проверить", "Тексеру"], toReview: ["на ручную проверку", "өзіңіз тексеруге"],
  reviewHint: ["низкая уверенность, проверьте вручную", "сенімділік төмен, өзіңіз тексеріңіз"],
  excavLoad: ["Очередь у экскаваторов по часам", "Сағат бойынша экскаватор кезегі"],
  fuel: ["Топливо на простое", "Тоқтаудағы жанармай"], liters: ["л", "л"],
  engineH: ["ч с работающим двигателем", "сағат қозғалтқыш қосулы"],
  rate: ["л/ч на холостом", "бос жүрісте л/сағ"], assumption: ["расход — допущение", "шығын — жорамал"],
  loading: ["Загрузка…", "Жүктелуде…"],
  error: ["Нет связи с сервером. Запустите make demo.", "Сервермен байланыс жоқ. make demo іске қосыңыз."],
} satisfies Record<string, [string, string]>;

export type UIKey = keyof typeof UI;

export function makeT(lang: Lang, meta: Meta | null) {
  const i = lang === "kz" ? 1 : 0;
  const t = (k: UIKey) => UI[k][i];
  const cause = (c: string) => meta?.i18n.causes[c]?.[lang] ?? c;
  const value = (raw: string) => {
    const low = raw.toLowerCase();
    for (const [token, names] of meta?.i18n.values ?? []) if (low.includes(token)) return names[lang];
    return raw;
  };
  const fmt = (n: number, d = 0) => n.toLocaleString("ru-RU", { minimumFractionDigits: d, maximumFractionDigits: d });
  const hour = (h: number) => (lang === "ru" ? `${h}-й час` : `${h}-сағат`);
  const tripFactor = (g: string, r: Trip) => {
    const ru = lang === "ru";
    switch (g) {
      case "distance": return ru ? `Расстояние ${fmt(r.dist, 1)} км` : `Қашықтық ${fmt(r.dist, 1)} км`;
      case "payload": return ru ? `Груз ${fmt(r.pay)} т` : `Жүк ${fmt(r.pay)} т`;
      case "grade": return ru ? `Уклон ${fmt(r.grade, 1)}%` : `Көлбеу ${fmt(r.grade, 1)}%`;
      case "surface": return cap(value(r.surf));
      case "weather": return ru ? `Погода: ${value(r.weather)}` : `Ауа райы: ${value(r.weather)}`;
      case "queue_load": return ru ? `Очередь на погрузке: ${r.ql}` : `Тиеудегі кезек: ${r.ql}`;
      case "queue_unload": return ru ? `Очередь на разгрузке: ${r.qu}` : `Түсірудегі кезек: ${r.qu}`;
      case "truck_model": return r.model;
      case "shift_hour": return ru ? `${r.sh + 1}-й час смены` : `Ауысымның ${r.sh + 1}-сағаты`;
      default: return g;
    }
  };
  const SHORT: Record<string, [string, string]> = {
    distance: ["Расстояние", "Қашықтық"], surface: ["Покрытие", "Жабын"], payload: ["Груз", "Жүк"],
    grade: ["Уклон", "Көлбеу"], queue_load: ["Погрузка", "Тиеу"], queue_unload: ["Разгрузка", "Түсіру"],
    weather: ["Погода", "Ауа райы"], truck_model: ["Модель", "Модель"], shift_hour: ["Час смены", "Сағат"],
  };
  const tripShort = (g: string) => SHORT[g]?.[i] ?? g;
  return { t, cause, value, fmt, hour, tripFactor, tripShort, lang };
}

export const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
export const soft = (hex: string, a = 0.2) => {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`;
};
export const shiftLabel = (k: string) => `${k.slice(8, 10)}.${k.slice(5, 7)}, ${k.slice(11)}`;

export type T = ReturnType<typeof makeT>;
export const I18n = createContext<T>(makeT("ru", null));
export const useT = () => useContext(I18n);
