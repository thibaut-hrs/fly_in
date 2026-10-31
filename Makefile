UV = uv
PROJECT = fly_in.py
GUI = gui.main

install:
	$(UV) sync

vmod:
	$(UV) run python -m $(GUI)

tmod:
	$(UV) run python $(PROJECT)

run:
	@echo "Starting Visual mod for Fly In..."
	make vmod

lint:
	$(UV) run flake8 --exclude=.venv/ .
	$(UV) run mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

debug:
	$(UV) run python -m pdb $(PROJECT)

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +


.PHONY: install run lint debug clean
