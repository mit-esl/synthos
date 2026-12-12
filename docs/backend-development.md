# Backend development

The first Django slice defines the schema and database checks. It seeds the two site keys and four research group keys, but does not import any people or research data. The Django admin is a **superuser-only bootstrap tool**, not the scoped editor interface.

For issues, branches, code review, and releases, see the [development process](development-process.md).

## Run locally

Use Python 3.13 or newer, uv, and a local PostgreSQL instance. Create a development database and use a role that can create test databases. Set both URLs before running the full backend checks; use disposable development credentials, never production credentials.

```bash
export DATABASE_URL='postgresql://esl:your-local-password@127.0.0.1:5432/esl'
export TEST_DATABASE_URL="$DATABASE_URL"
uv sync --locked
uv run --locked python manage.py migrate
uv run --locked python manage.py createsuperuser
make backend-check
uv run --locked python manage.py runserver
```

The admin is at <http://127.0.0.1:8000/admin/>. The web health check is `/healthz/`.

## Run with Docker and PostgreSQL

Like SERG25, the Compose `web` service uses the existing `divio-local-lb` network and advertises `synthos.local.stoppani.name` to the local reverse proxy. Start the shared proxy before starting `web`. Only `web` joins that network; PostgreSQL and the test runner stay on the project's network. The backend uses the private `esl-postgres` alias so it does not resolve another stack's `db` on the shared network.

```bash
docker compose build web test
docker compose run --rm web python manage.py migrate
docker compose run --rm web python manage.py createsuperuser
docker compose up web
```

The Docker admin is at <https://synthos.local.stoppani.name/admin/>; set `VIRTUAL_HOST` to override the local hostname. Compose does not bind a host port for Django, so it can run alongside the docs preview on `localhost:8000`.

Run `docker compose run --rm test` for the pytest suite against PostgreSQL 18. Compose supplies both database URLs on the private network. Outside Compose, set `DATABASE_URL` for Django commands and `TEST_DATABASE_URL` for pytest.

Generated files go under the Git-ignored `.artifacts/` directory: `make docs-build` writes `.artifacts/site/`, and Django's `collectstatic` writes `.artifacts/staticfiles/`. Database and uploaded media files are runtime data, not build artifacts.

The Dockerfile also has a non-root runtime target. It requires `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, and `DATABASE_URL`; run migrations separately. Production ingress/TLS and managed storage remain deployment work. The local Compose credentials and settings are for development only.

## Model boundaries

- `synthos.accounts` keeps login accounts separate from public profiles and records verified external identities by issuer and subject. `synthos.catalog` stores affiliations, research areas, projects and their contributors, ordered publication authors, media metadata, and source identifiers.
- One content identity anchors the typed catalog records, revisions, grants, and placements. Addressable models use native UUID keys and explicit prefixes for future API serialization. An empty owning group means ESL umbrella ownership, not a fifth group; public attribution and site placement are separate.
- The catalog holds draft editorial data separately from the approved revision selected for each site. A draft does not move an existing placement. Revision snapshot creation, immutable approval, permission checks, and publication transactions still need workflow services before any editor or public APIs are enabled.
- Own-profile and assigned-project grants do not derive from names, email addresses, affiliation tags, or public project credits. The model stores verified profile links and separate project editing assignments. The scoped editor UI, REST exports, MCP, and build triggers are not enabled yet.

## Touchstone setup is not enabled

The PEARL Rigging reference documents an MIT Okta SAML registration for an Authentik source and a separate Authentik-protected app using forward-auth. For ESL, use that registration process as a reference, not its metadata, certificates, credentials, or endpoints. Ask MIT IS&T to provision the ESL service and verify the stable subject. The planned downstream Django integration is Authentik OIDC; do not treat proxy headers or an email match as a verified account link. This milestone stores identity links but does not implement the login flow.
