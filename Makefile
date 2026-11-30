# First interpreter in this list with Python 3.11-3.13 (the pinned wheels cover these).
# Override with: make setup PY=/path/to/python
PY ?= $(shell for p in python3.12 python3.11 python3.13 python3; do \
	command -v $$p >/dev/null 2>&1 && $$p -c 'import sys; sys.exit(not (3, 11) <= sys.version_info[:2] <= (3, 13))' 2>/dev/null \
	&& echo $$p && break; done)
VENV := .venv
RUN := $(VENV)/bin/python

.PHONY: setup train predict validate test shift-check demo frontend sample clean

setup:
	@test -n "$(PY)" || { echo "Python 3.11-3.13 not found. Install one or run: make setup PY=/path/to/python"; exit 1; }
	@echo "Using $(PY) ($$($(PY) --version))"
	$(PY) -m venv $(VENV)
	$(RUN) -m pip install --upgrade pip -q
	$(RUN) -m pip install -r requirements.txt -r requirements-dev.txt -q

train:
	$(RUN) -m src.train_stops
	$(RUN) -m src.train_trips

predict:
	$(RUN) -m src.predict

validate:
	$(RUN) data/validate.py submission

test:
	$(RUN) -m pytest -q

shift-check:
	$(RUN) scripts/check_shift.py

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
