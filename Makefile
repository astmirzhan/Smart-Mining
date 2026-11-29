PY ?= python3.12
VENV := .venv
RUN := $(VENV)/bin/python

.PHONY: setup train predict validate demo sample clean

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
	$(RUN) data/validate.py submission/predictions_stops.csv submission/predictions_trips.csv

demo:
	@test -f models/stops.joblib || $(MAKE) train
	$(RUN) -m streamlit run app/demo.py

sample:
	$(RUN) scripts/make_sample_data.py

clean:
	rm -rf models reports/metrics.json submission/*.csv
