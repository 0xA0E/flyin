# Variables
PYTHON = python3
PIP = pip
MAIN = main.py

.PHONY: install run debug clean lint lint-strict

install:
	$(PIP) install mypy flake8 pytest

run:
	@if [ -z "$(ARGS)" ]; then echo "Provide ARGS='map.txt'. Usage: make run ARGS=\"map.txt\""; exit 1; fi
	$(PYTHON) $(MAIN) $(ARGS)

debug:
	@if [ -z "$(ARGS)" ]; then echo "Provide ARGS='map.txt'. Usage: make debug ARGS=\"map.txt\""; exit 1; fi
	$(PYTHON) -m pdb $(MAIN) $(ARGS)

clean:
	rm -rf __pycache__
	rm -rf .mypy_cache
	rm -rf .pytest_cache
	find . -type f -name "*.pyc" -delete

lint:
	flake8 .
	mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs
