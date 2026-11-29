PY ?= python3.12
VENV := .venv
RUN := $(VENV)/bin/python

.PHONY: setup train predict validate demo frontend sample clean

setup:
	$(PY) -m venv $(VENV)
	$(RUN) -m pip install --upgrade pip -q
	$(RUN) -m pip install -r requirements.txt -q

train:
	$(RUN) -m src.train_stops
	$(RUN) -m src.train_trips

predict:
	$(RUN) -m src.predict

validate:
	$(RUN) data/validate.py submission

demo:
	@test -f models/stops.joblib || $(MAKE) train
	@echo "Demo: http://localhost:8501"
	$(RUN) -m uvicorn src.api:app --host 127.0.0.1 --port 8501

frontend:
	cd frontend && npm ci && npm run build



sample:
	$(RUN) scripts/make_sample_data.py

clean:
	rm -rf models reports/metrics.json submission/*.csv
