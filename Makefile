.PHONY: install prepare git-secrets test test-cov format lint lint-workflows specs build test-installed publish publish-test clean

PYTHON_VERSION := 3.13
# OpenSpec CLI, pinned to the version that generated the skills under .agents/skills/ (`$(OPENSPEC) update` refreshes
# them); npx caches the package after the first run. CI and the dmux gate call `make specs`. Keep the global install
# (npm i -g) at the same version: the planner runs the global `openspec`.
OPENSPEC := npx -y @fission-ai/openspec@2.3.0

install: clean
	@uv venv --python $(PYTHON_VERSION)
	@echo "Installing runtime and dev dependencies..."
	@uv sync --python $(PYTHON_VERSION) --group dev
	@echo "Installing package in editable mode..."
	@uv pip install -e .

prepare: install git-secrets
	@echo "Installing pre-commit hooks..."
	@uv run --python $(PYTHON_VERSION) pre-commit install --hook-type pre-commit --hook-type commit-msg
	@echo "Building the hook environments (actionlint's Go toolchain included)..."
	@uv run --python $(PYTHON_VERSION) pre-commit install-hooks

git-secrets:
	@bash scripts/setup_git_secrets.sh

test:
	@echo "Running tests..."
	@uv run --python $(PYTHON_VERSION) pytest tests/ -v

test-cov:
	@echo "Running tests with coverage..."
	@uv run --python $(PYTHON_VERSION) pytest tests/ --cov=keyrotator --cov-report=term-missing --cov-report=html --cov-report=lcov --cov-branch -v
	@echo ""
	@echo "Coverage reports generated:"
	@echo "  - HTML: htmlcov/index.html"
	@echo "  - LCOV: coverage.lcov (for VS Code Coverage Gutters)"

format:
	@echo "Formatting code..."
	@uv run --python $(PYTHON_VERSION) ruff format .
	@uv run --python $(PYTHON_VERSION) ruff check --fix .
	@echo "Running type checks..."
	@uv run --python $(PYTHON_VERSION) mypy keyrotator .claude/hooks/planner-guard.py

lint:
	@uv run --python $(PYTHON_VERSION) ruff check .
	@uv run --python $(PYTHON_VERSION) ruff format --check .
	@uv run --python $(PYTHON_VERSION) mypy keyrotator .claude/hooks/planner-guard.py

# The workflow audits on request. No CI check of its own: Pre-commit runs both hooks on every pull request.
lint-workflows:
	@uv run --python $(PYTHON_VERSION) pre-commit run actionlint --all-files
	@uv run --python $(PYTHON_VERSION) pre-commit run zizmor --all-files

# Validate the OpenSpec changes and specs (the same check as the CI "OpenSpec" job and the dmux gate): strict, and
# every review.md still covers the plan it reviewed (scripts/validate_specs.py says why)
specs:
	@python3 scripts/validate_specs.py $(OPENSPEC)

build:
	@echo "Building package..."
	@uv run --python $(PYTHON_VERSION) python -m build
	@echo "Built packages:"
	@ls -la dist/

test-installed: build
	@echo "Installing and testing package..."
	@uv pip install dist/keyrotator-*-py3-none-any.whl --force-reinstall
	@echo "import keyrotator; print(f'Version: {keyrotator.__version__}')" | uv run --python $(PYTHON_VERSION) python

publish:
	@echo "Releases are tagged by CD (.github/workflows/cd.yml) on merge to main: a GitHub release, never PyPI."
	@echo "Use 'make publish-test' for a local preflight check."
	@exit 1

publish-test: build
	@echo "Running publish preflight checks..."
	@uv run --python $(PYTHON_VERSION) python -m twine check dist/*
	@echo "Preflight checks passed."

clean:
	@echo "Cleaning artifacts..."
	@rm -rf .venv
	@rm -rf .pytest_cache
	@rm -rf dist/
	@rm -rf htmlcov/
	@rm -rf .coverage
	@rm -rf coverage.lcov
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
