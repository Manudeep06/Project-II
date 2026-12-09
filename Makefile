.PHONY: install test lint typecheck check phase1

install:
	python -m pip install -e ".[dev]"

test:
	python -m pytest

lint:
	python -m ruff check src tests

typecheck:
	python -m mypy src/dartrd

check: lint test

phase1:
	dartrd check-config --config configs/foundation.yaml
	dartrd init-run --config configs/foundation.yaml --root .
