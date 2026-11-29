<div align="center">

<img src="docs/readme/banner.png" alt="Smart Mining Dispatcher — почему стоит каждый карьерный самосвал и сколько займёт рейс" width="100%" />

# Smart Mining Dispatcher

**Причина каждого простоя · прогноз времени рейса · дашборд для диспетчера на RU / ҚАЗ.**

<p align="center">
  <img src="https://img.shields.io/badge/Built_for-AI_Hackathon_2026_·_Семей-15171C?style=for-the-badge&labelColor=7B5BE4" alt="Built for AI Hackathon 2026, Семей" />
  <a href="https://github.com/astmirzhan/smart-mining/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/astmirzhan/smart-mining/ci.yml?branch=main&style=for-the-badge&label=CI&logo=githubactions&logoColor=white" alt="CI status" /></a>
  <img src="https://img.shields.io/badge/macro--F1-0.648_vs_0.631-C4EBB5?style=for-the-badge&labelColor=15171C" alt="macro-F1 0.648 vs baseline 0.631" />
  <img src="https://img.shields.io/badge/MAE-2.37_vs_2.44_min-C4EBB5?style=for-the-badge&labelColor=15171C" alt="MAE 2.37 vs baseline 2.44 min" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/LightGBM-4.5-9ACD32?style=for-the-badge" alt="LightGBM 4.5" />
  <img src="https://img.shields.io/badge/scikit--learn-1.5-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white" alt="scikit-learn 1.5" />
  <img src="https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React-18-20232A?style=for-the-badge&logo=react&logoColor=61DAFB" alt="React 18" />
  <img src="https://img.shields.io/badge/TypeScript-5-3178C6?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/RU_·_ҚАЗ-2_languages-7B5BE4?style=for-the-badge&labelColor=15171C" alt="Русский и казахский" />
</p>

</div>

---

## ⛏️ Что это

На карьере самосвалы возят породу от экскаватора к дробилке или в отвал и часть времени стоят: в очереди, на заправке, из-за поломки, погоды или взрывных работ. Сейчас причину записывают вручную и неточно, поэтому руководитель не видит, где теряется время, а диспетчер не знает заранее, сколько займёт рейс.

Smart Mining Dispatcher решает обе задачи моделями машинного обучения и показывает результат в дашборде, где у каждого прогноза есть понятное объяснение.

| | |
| --- | --- |
| **Для кого** | Диспетчер карьера и руководитель смены |
| **Задача А** | Причина каждой остановки, одна из 9: очереди, перестановка экскаватора, поломка, заправка, пересменка, погода, взрывы, без причины |
| **Задача Б** | Время полного цикла рейса в минутах и вклад каждого фактора |
| **Что видит диспетчер** | Причину, уверенность модели и почему; простой за смену по часам и причинам; самосвалы с наибольшими потерями; режим «что если» для рейса |

## 📊 Результаты

Валидация по времени, как устроен тест: модель учится на ранних днях и проверяется на более поздних, три окна. Baseline организаторов (`baseline/run.py`: LogisticRegression и Ridge) обучен на тех же окнах.

| Окно проверки | macro-F1 ↑ наше | baseline | MAE ↓ наше, мин | baseline, мин |
| --- | --- | --- | --- | --- |
| 50–65% train | **0.629** | 0.612 | **2.450** | 2.510 |
| 65–80% train | **0.660** | 0.640 | **2.344** | 2.419 |
| 80–100% train | **0.655** | 0.640 | **2.324** | 2.378 |
| **Среднее** | **0.648** | 0.631 | **2.373** | 2.435 |

Лучше baseline по обеим метрикам на каждом окне. Файлы ответов лежат в [`submission/`](submission) и проходят `validate.py` организаторов. F1 по классам, confusion matrix и коэффициенты модели рейсов: [`reports/metrics.json`](reports/metrics.json).

## 🖥️ Дашборд

<img src="docs/readme/screens.png" alt="Экраны «Остановки» и «Рейсы» на ноутбуке" width="100%" />

<p align="center">
  <img src="docs/readme/phones.png" alt="Дашборд на телефоне на русском и казахском" width="82%" />
</p>

- **Остановки.** Карточка остановки с причиной, уверенностью и двумя главными подсказками модели, простой по часам смены, причины простоя, лента самосвалов с наибольшими потерями и таблица с вкладками по группам причин.
- **Рейсы.** Прогноз цикла, «обычный рейс» и вклад каждого фактора в минутах. В режиме «что если» груз, расстояние, уклон, очереди, покрытие и погода меняются слайдерами, прогноз пересчитывается сразу.
- **Объяснения без LLM.** Все числа идут из модели: для причин это вклады признаков LightGBM (`pred_contrib`, SHAP), для рейсов это коэффициенты линейной модели, умноженные на отличие от среднего рейса. Работает локально, без внешних API.

## 🧠 Как работают модели

```mermaid
%%{init: {"theme": "base", "themeVariables": {"primaryColor": "#EEE8FD", "primaryTextColor": "#15171C", "primaryBorderColor": "#7B5BE4", "lineColor": "#7B5BE4", "secondaryColor": "#C4EBB5", "tertiaryColor": "#F3F3F6", "fontFamily": "monospace"}}}%%
flowchart LR
  subgraph A["⛔ Задача А · причина простоя"]
    A1["📍 Признаки остановки<br/>место · двигатель · очередь<br/>длительность · скорость<br/>погода · взрывы · время до пересменки"] --> A2["🌲 LightGBM multiclass<br/>сильная регуляризация<br/>смягчённые веса классов"]
    A2 --> A3["🏷️ Одна из 9 причин<br/>+ уверенность + SHAP-вклады"]
  end
  subgraph B["⏱️ Задача Б · время рейса"]
    B1["🚛 Признаки рейса<br/>расстояние · груз · уклон<br/>очереди · покрытие · погода<br/>модель самосвала · час смены"] --> B2["📐 Медианная L1-регрессия<br/>взаимодействия груз × расстояние × уклон"]
    B2 --> B3["🕒 Минуты цикла<br/>+ вклад каждого фактора"]
  end
```

**Причина простоя.** LightGBM на признаках самой остановки. Веса редких классов смягчены (степень 0,25–0,5 от обратной частоты): полные веса заставляют модель слишком часто выбирать редкие причины.

**Время рейса.** Время цикла в данных почти линейно: около 5 минут на километр, +1,3 минуты за машину в очереди, около +2 минут за дождь, пыль или туман. Шум с длинным хвостом вверх, поэтому медианная регрессия, которая напрямую минимизирует MAE, обходит и Ridge, и бустинг.

| Что проверили | Результат |
| --- | --- |
| История самосвала: время с прошлой остановки и заправки | без прироста: остановки в данных независимы |
| «Сколько машин стоят одновременно» | без прироста: кроме пересменки, причины во времени не группируются |
| Наивный Байес и смесь с бустингом | прирост в пределах шума |
| LightGBM для времени рейса | 2.397 против 2.373 у линейной модели |

Подробно о признаках, валидации и ограничениях: [`docs/approach.md`](docs/approach.md). Эксперименты: [`scripts/experiments/`](scripts/experiments).

## 🧪 Валидация

```mermaid
%%{init: {"theme": "base", "themeVariables": {"primaryColor": "#F3F3F6", "primaryTextColor": "#15171C", "primaryBorderColor": "#15171C", "lineColor": "#7B5BE4", "secondaryColor": "#C4EBB5", "tertiaryColor": "#EEE8FD", "fontFamily": "monospace"}}}%%
flowchart LR
  T["📅 train · 1–28 октября<br/>отсортирован по времени"] --> F1["окно 1<br/>учим 0–50% · проверяем 50–65%"]
  T --> F2["окно 2<br/>учим 0–65% · проверяем 65–80%"]
  T --> F3["окно 3<br/>учим 0–80% · проверяем 80–100%"]
  F1 & F2 & F3 --> M["📈 среднее по окнам<br/>+ тот же baseline"]
  M --> FIN["🏁 финальная модель<br/>на всём train"]
```

- Тест идёт позже по времени (29 октября – 3 ноября), поэтому никакого случайного разбиения.
- ID самосвалов в признаки не входят: около 20% теста относится к участку с изменёнными условиями.
- Тест не участвует ни в обучении, ни в подборе признаков.

## 🏗️ Как устроено

```mermaid
%%{init: {"theme": "base", "themeVariables": {"primaryColor": "#F3F3F6", "primaryTextColor": "#15171C", "primaryBorderColor": "#15171C", "lineColor": "#7B5BE4", "secondaryColor": "#EEE8FD", "tertiaryColor": "#C4EBB5", "fontFamily": "monospace"}}}%%
flowchart LR
  subgraph Data["📂 data/ · не в репозитории"]
    CSV["stops / trips<br/>train · test"]
  end
  subgraph ML["🐍 src/"]
    FE["features.py<br/>trip_linear.py"] --> TR["train_stops.py<br/>train_trips.py"]
    TR --> MD[("models/*.joblib")]
    MD --> PR["predict.py"]
  end
  subgraph App["🖥️ Демо"]
    API["FastAPI<br/>src/api.py"] --> UI["React · TypeScript<br/>Tailwind · Recharts"]
  end
  CSV --> FE
  PR --> SUB["📄 submission/*.csv"]
  MD --> API
```

- **ML:** pandas, LightGBM, scikit-learn. Детерминированное обучение: фиксированные сиды, `deterministic=True`, фиксированное число потоков, решатель HiGHS у линейной модели.
- **API:** FastAPI отдаёт остановки с пояснениями (`GET /api/stops`), рейсы и прогноз «что если» (`POST /api/forecast`). Документация: `http://localhost:8501/api/docs`.
- **Фронт:** React 18, TypeScript, Tailwind, Recharts, Framer Motion. Собранный `frontend/dist/` лежит в репозитории, поэтому для запуска демо нужен только Python.

## ✅ Качество

| Проверка | Что покрывает |
| --- | --- |
| CI · ML pipeline | обучение обеих моделей и предсказания на синтетических данных той же схемы |
| CI · frontend | строгая проверка TypeScript и production-сборка |
| `make validate` | формат файлов ответов скриптом организаторов |
| повторный `make train predict` | побайтно те же файлы ответов |

## 🛠️ Запуск

```bash
# данные из стартового архива организаторов -> data/
#   stops_train.csv, stops_test.csv, trips_train.csv, trips_test.csv, validate.py, evaluate.py

make setup      # .venv и зависимости с закреплёнными версиями (Python 3.11+)
make train      # обе модели, около 2 минут, метрики в reports/metrics.json
make predict    # submission/predictions_stops.csv и predictions_trips.csv
make validate   # проверка формата скриптом организаторов
make demo       # дашборд: http://localhost:8501
```

Без данных хакатона пайплайн можно проверить на синтетике: `make sample`, затем `DATA_DIR=data/sample make train predict`. Пересобрать фронт: `make frontend` (нужен Node.js 20+). Ссылки сразу на нужный экран: `?tab=trips`, `?lang=kz`.

## 📁 Структура

```
src/            признаки, обучение, предсказания, пояснения RU/KZ, FastAPI
frontend/       React-дашборд (исходники и собранный dist/)
submission/     итоговые файлы ответов
reports/        метрики валидации
scripts/        сравнение с baseline, эксперименты, синтетические данные
docs/           подход и ограничения, картинки для README
```

## ⚠️ Ограничения

- Данные синтетические, для реального карьера модель нужно дообучить на телеметрии.
- Причины сильно перекрываются: у четверти погодных остановок погода ясная, поэтому потолок macro-F1 около 0.66. Хуже всего распознаются «без причины», погода и перестановка экскаватора.
- Метки изменённого участка в тесте нет, поэтому качество на этих 20% заранее не оценить. Модели специально выбраны простыми и регуляризованными.

## 👥 Команда

| | Роль |
| --- | --- |
| **[astmirzhan](https://github.com/astmirzhan)** | ML-модели, бэкенд, фронтенд |

<div align="center">

**Smart Mining Dispatcher** · сделано для AI Hackathon 2026 · трек Абайской области, Семей

<sub>Данные хакатона синтетические и предоставлены организаторами только для кейса, поэтому в репозитории их нет.</sub>

</div>
