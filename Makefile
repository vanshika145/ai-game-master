.PHONY: run test eval

PYTHON ?= python

run:
	$(PYTHON) -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

test:
	$(PYTHON) -m pytest -v

eval:
	@echo "Evaluation harness placeholder - will be implemented in the evaluation milestone."
	$(PYTHON) -c "import json, pathlib; print('eval_results.json exists:', pathlib.Path('eval_results.json').exists())"
