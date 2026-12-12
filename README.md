# ESL / SERG shared content backend

Start with the [project brief](docs/index.md). The [backend requirements](docs/backend-requirements.md), [use cases and launch checks](docs/use-cases.md), and [sources and migration plan](docs/source-findings.md) make up the rest of the documentation site.

GitHub organizations: [mit-esl](https://github.com/mit-esl) for ESL and [mit-serg](https://github.com/mit-serg) for SERG.

## Run the backend

```bash
uv sync --locked
uv run --locked python manage.py migrate
uv run --locked python manage.py createsuperuser
uv run --locked python manage.py runserver
```

Open <http://127.0.0.1:8000/admin/> for the superuser-only bootstrap admin. Run `make backend-check` for Ruff, pytest, and migration checks. Use the [backend development guide](docs/backend-development.md) to run the PostgreSQL/Docker setup and see what's implemented.

## Work on the docs

The Markdown source lives in `docs/` and [Zensical](https://zensical.org/) is configured in `zensical.toml`. From this directory, use [uv](https://docs.astral.sh/uv/) to run the pinned Zensical version; lint targets also require Node.js 22 or later and npm.

| Command | What it does |
| --- | --- |
| `make docs-serve` | Preview with live reload at <http://localhost:8000>. |
| `make docs-lint` | Lint this README and the Markdown pages under `docs/` with Markdownlint. |
| `make docs-build` | Check internal links and generate the static site in `.artifacts/site/` in strict mode. |
| `make docs-check` | Run the linter and strict build together. |
