# Synthos — shared publishing backend for ESL and SERG

Start with the [project brief](docs/index.md). The [backend requirements](docs/backend-requirements.md), [use cases and launch checks](docs/use-cases.md), and [sources and migration plan](docs/source-findings.md) make up the rest of the documentation site.

Backend repository: [mit-esl/synthos](https://github.com/mit-esl/synthos). GitHub organizations: [mit-esl](https://github.com/mit-esl) for ESL and [mit-serg](https://github.com/mit-serg) for SERG.

## Contribute

Start with the [development process](docs/development-process.md) for issues, branches, reviews, and releases. Run `make changelog` to generate a day-grouped changelog from Git. See [agent instructions](AGENTS.md) for coding agents.

## Run the backend

With Docker Compose and the shared local proxy running:

```bash
docker compose run --rm --build web python manage.py migrate
docker compose run --rm web python manage.py createsuperuser
docker compose up web
```

Open <https://synthos.local.stoppani.name/admin/> for the superuser-only bootstrap admin. See the [backend development guide](docs/backend-development.md) for tests or to run directly against PostgreSQL without Docker.

## Work on the docs

The Markdown source lives in `docs/` and [Zensical](https://zensical.org/) is configured in `zensical.toml`. From this directory, use [uv](https://docs.astral.sh/uv/) to run the locked `docs` dependency group in isolation from the backend. Markdown linting also requires Node.js 22 or later and npm.

| Command | What it does |
| --- | --- |
| `make docs-serve` | Preview with live reload at <http://localhost:8000>. |
| `make docs-lint` | Lint repository Markdown, including `docs/` and GitHub templates. |
| `make docs-build` | Check internal links and generate the static site in `.artifacts/site/` in strict mode. |
| `make docs-check` | Run the linter and strict build together. |
