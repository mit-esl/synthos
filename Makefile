.PHONY: docs-check docs-lint docs-build docs-serve backend-check lint test
.PHONY: changelog release-metadata

docs-check: docs-lint docs-build

docs-lint:
	npx --yes markdownlint-cli2@0.24.2

docs-build:
	uv run --locked --isolated --only-group docs zensical build --strict

docs-serve:
	uv run --locked --isolated --only-group docs zensical serve

backend-check: lint test
	uv run --locked python manage.py check
	uv run --locked python manage.py makemigrations --check --dry-run

lint:
	uv run --locked ruff check synthos manage.py
	uv run --locked ruff format --check synthos manage.py

test:
	uv run --locked pytest

changelog: release-metadata

release-metadata:
	python3 -m synthos.release_metadata
