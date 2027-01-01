# Each line of a recipe runs in its own shell, so activating .venv would not
# carry over to the next line. We call the Python inside .venv directly.

# Used only to create .venv. Needs Python 3.12 or newer. To choose another one:
#   make install PYTHON=python3.12
PYTHON ?= python3
VENV_PYTHON := .venv/bin/python

.PHONY: install dev test lint format typecheck check

install: $(VENV_PYTHON)
	$(VENV_PYTHON) -m pip install -r requirements-dev.txt

# Runs only when .venv does not exist yet.
$(VENV_PYTHON):
	@$(PYTHON) -c "import sys; sys.exit(sys.version_info < (3, 12))" || \
		{ echo "Python 3.12 or newer is required. See PYTHON in the Makefile."; exit 1; }
	$(PYTHON) -m venv .venv

dev:
	$(VENV_PYTHON) -m uvicorn app.main:create_app --factory --reload

test:
	$(VENV_PYTHON) -m pytest

lint:
	$(VENV_PYTHON) -m ruff check .
	$(VENV_PYTHON) -m ruff format --check .

format:
	$(VENV_PYTHON) -m ruff check --fix .
	$(VENV_PYTHON) -m ruff format .

typecheck:
	$(VENV_PYTHON) -m mypy

check: lint typecheck test
