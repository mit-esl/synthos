.PHONY: docs-check docs-lint docs-build docs-serve backend-check lint test

docs-check: docs-lint docs-build

docs-lint:
	npx --yes markdownlint-cli2@0.24.2

docs-build:
	uv run --no-project --with-requirements requirements-docs.txt zensical build --strict

docs-serve:
	uv run --no-project --with-requirements requirements-docs.txt zensical serve

backend-check: lint test
	uv run --locked python manage.py check
	uv run --locked python manage.py makemigrations --check --dry-run

lint:
	uv run --locked ruff check esl manage.py
	uv run --locked ruff format --check esl manage.py

test:
	uv run --locked pytest
