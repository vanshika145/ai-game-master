.PHONY: run test eval

PYTHON ?= python

run:
	$(PYTHON) -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

test:
	$(PYTHON) -m pytest -v

eval:
	$(PYTHON) -m eval.run_eval
