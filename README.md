<div align="center">

<img src="docs/readme/banner.png" alt="Smart Mining Dispatcher — почему стоит каждый карьерный самосвал и сколько займёт рейс" width="100%" />

# Smart Mining Dispatcher

**Причина каждого простоя · прогноз времени рейса · дашборд диспетчера на RU / ҚАЗ**

<p align="center">
  <a href="https://github.com/astmirzhan/Smart-Mining/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/astmirzhan/smart-mining/ci.yml?branch=main&style=for-the-badge&label=CI&logo=githubactions&logoColor=white" alt="CI status" /></a>
  <img src="https://img.shields.io/badge/macro--F1-0.658_vs_0.631-C4EBB5?style=for-the-badge&labelColor=15171C" alt="macro-F1 0.658 vs baseline 0.631" />
  <img src="https://img.shields.io/badge/MAE-2.37_vs_2.44_min-C4EBB5?style=for-the-badge&labelColor=15171C" alt="MAE 2.37 vs baseline 2.44 min" />
  <img src="https://img.shields.io/badge/Python-3.11–3.13-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11–3.13" />
</p>

AI Hackathon 2026 · трек Абайской области, Семей · кейс Smart Mining

</div>

## 🎬 Демо

https://github.com/user-attachments/assets/168683c0-b469-4a81-a919-6599cfd8a31a

2 минуты, RU и KZ · [MP4](https://raw.githubusercontent.com/astmirzhan/Smart-Mining/main/docs/demo/smart-mining-demo.mp4)

## 📊 Результаты

Валидация по времени, 3 окна (тест идёт позже train). Baseline организаторов обучен на тех же окнах.

| Окно | macro-F1 ↑ | baseline | MAE, мин ↓ | baseline |
| --- | --- | --- | --- | --- |
| 50–65% | **0.644** | 0.612 | **2.450** | 2.510 |
| 65–80% | **0.666** | 0.640 | **2.344** | 2.419 |
| 80–100% | **0.663** | 0.640 | **2.324** | 2.378 |
| **Среднее** | **0.658** | 0.631 | **2.373** | 2.435 |

Ответы: [`submission/`](submission), проходят `validate.py`. Метрики по классам: [`reports/metrics.json`](reports/metrics.json).

## 🛠️ Запуск

```bash
# положить в data/: stops_*.csv, trips_*.csv, validate.py, evaluate.py из стартового архива
make setup      # окружение (Python 3.11–3.13)
make train      # обе модели, ~2 мин
make predict    # submission/predictions_stops.csv, predictions_trips.csv
make validate   # проверка формата
make test       # 23 теста по ТЗ
make demo       # http://localhost:8501
```

Повторный запуск даёт побайтно те же файлы ответов.

## 🧠 Модели

**А. Причина простоя** — LightGBM multiclass, 3 сида, смягчённые веса редких классов.
Признаки: место, двигатель, очередь впереди, длительность, скорость до остановки, погода, взрывы рядом, время суток, минуты до пересменки, начало ровно на минуте (так записаны 73% пересменок и 1–2% остальных; +0.010 macro-F1).

**Б. Время рейса** — линейная медианная (L1) регрессия: напрямую минимизирует MAE, обошла Ridge и LightGBM (2.373 против 2.397).
Признаки: расстояние, груз, уклон и их взаимодействия, очереди, покрытие, погода, модель самосвала, час смены.

ID самосвалов в признаках нет. Все пояснения в демо — вклады из модели (SHAP для А, коэффициенты для Б), без LLM и внешних API.

Эксперименты и разбор данных: [`docs/approach.md`](docs/approach.md).

## 🖥️ Дашборд

<img src="docs/readme/screens.png" alt="Экраны «Остановки» и «Рейсы»" width="100%" />

- **Остановки** — причина, уверенность и почему; что требует внимания сейчас; «Верно / Исправить» для неуверенных остановок.
- **Рейсы** — прогноз с диапазоном (8 из 10 рейсов), вклад факторов, «что если».
- **Сводка** — потери времени и топлива, резерв по модели рейсов, очередь у экскаваторов по часам, сравнение смен, отчёт файлом.

## ⚠️ Ограничения

- Данные синтетические; причины сильно перекрываются, потолок macro-F1 ≈ 0.66.
- На рейсах, похожих на тест, MAE выше (2.47 против 2.29 на проверке).
- Расхода топлива и номера экскаватора в данных нет: литры — оценка по заданному расходу, очередь — по часам.
- Правки диспетчера в демо не попадают ни в обучение, ни в ответы (тест не размечаем).

## 📁 Структура

```
src/         признаки, обучение, предсказание, API, тексты RU/KZ
frontend/    React-дашборд (собранный dist/ в репозитории)
submission/  файлы ответов
reports/     метрики
tests/       тесты по ТЗ
docs/        подход, видео, картинки
```

<div align="center"><sub>Данные хакатона в репозиторий не входят. · <a href="https://github.com/astmirzhan">astmirzhan</a></sub></div>
