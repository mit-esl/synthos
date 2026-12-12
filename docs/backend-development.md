# Backend development

The first Django slice defines the schema and database checks. Fresh installations start with an empty catalog. In the operations admin, create a research group for each independently managed group, lab or organization and a site for each destination. Use stable keys, public names and verified URLs from the deployment. Keep site configuration and site-only content in the frontend repositories; do not check real bootstrap records or role assignments into this backend. Existing installations retain their data. The Django admin is a **superuser-only bootstrap tool**, not the scoped editor interface.

For issues, branches, code review, and releases, see the [development process](development-process.md).

## Run locally

Use Python 3.13 or newer, uv, and a local PostgreSQL instance. Create a development database and use a role that can create test databases. Set both URLs before running the full backend checks; use disposable development credentials, never production credentials.

```bash
export DATABASE_URL='postgresql://synthos:your-local-password@127.0.0.1:5432/synthos'
export TEST_DATABASE_URL="$DATABASE_URL"
uv sync --locked
uv run --locked python manage.py migrate
uv run --locked python manage.py createsuperuser
make backend-check
uv run --locked python manage.py runserver
```

The admin is at <http://127.0.0.1:8000/admin/>. The web health check is `/healthz/`.

## Run with Docker and PostgreSQL

If you don't already have a `.env`, copy `.env.example` to `.env` and set `VIRTUAL_HOST` to a hostname served by your local proxy (no scheme or port). Compose reads `.env` automatically; keep it out of Git. The `web` service uses the existing `divio-local-lb` network. Start the shared proxy before starting `web`. Only `web` joins that network; PostgreSQL and the test runner stay on the project's network. The backend uses the private `synthos-postgres` alias so it does not resolve another stack's `db` on the shared network.

```bash
docker compose build web test
docker compose run --rm web python manage.py migrate
docker compose run --rm web python manage.py createsuperuser
docker compose up web
```

Open `https://<VIRTUAL_HOST>/admin/` using your configured hostname. For an existing PostgreSQL volume, preserve its `POSTGRES_DB`, `POSTGRES_USER` and `POSTGRES_PASSWORD` in `.env`. Changing these settings does not rename an existing database or role. Compose does not bind a host port for Django, so it can run alongside the docs preview on `localhost:8000`.

Run `docker compose run --rm test` for the pytest suite against PostgreSQL 18. Compose supplies both database URLs on the private network. Outside Compose, set `DATABASE_URL` for Django commands and `TEST_DATABASE_URL` for pytest.

Generated files go under the Git-ignored `.artifacts/` directory: `make docs-build` writes `.artifacts/site/`, and Django's `collectstatic` writes `.artifacts/staticfiles/`. Database and uploaded media files are runtime data, not build artifacts.

The Dockerfile also has a non-root runtime target. It requires `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, and `DATABASE_URL`; run migrations separately. Production ingress/TLS and managed storage remain deployment work. The local Compose credentials and settings are for development only.

## Cross-site acceptance fixture

Request `cross_site` in a catalog pytest test. It creates a synthetic catalog
in the test database and writes its private PDF to pytest's temporary media
root. It is not a seed command or a migration. Runtime and release images
exclude pytest fixtures and test modules.

Both `lab_site` and `network` publish the same `person`, `project` and
`paper`. Only `lab_site` includes `area`. Only `network` includes `legacy`,
even though that project carries a lab tag. Neither site should expose the
newer project `draft` or the paper's private PDF.

These expected outcomes describe one deployment, not built-in role defaults:

| Django account | Allow | Deny |
| --- | --- | --- |
| `editor` | Edit and publish lab-owned records without a second reviewer | Edit or publish the partner-owned `legacy` project |
| `publisher` | Publish `project` at existing destinations | Publish `paper`, add a destination or withdraw `project` |
| `curator` | Feature or remove a published placement on `network` | Edit record bodies, expose drafts or curate `lab_site` |
| `contributor` | Draft a linked profile bio or assigned `project` summary | Publish, change affiliations or edit `legacy` based on public credit |
| `ungranted` | Sign in through a Django test session and read public data | Read drafts or make editorial changes |

The fixture represents automatic approval with the same author and reviewer
on a published revision. The authorization tests exercise the matrix against
real grants and querysets. Approval and publication transactions are separate
from these permission checks.

## Scoped authorization

`EditorialRole` is a deployment-defined permission bundle. All permissions
start disabled. An `EditorialGrant` assigns a role to an account in one scope;
the role key is an identifier, not a permission. Neither login, Django staff
flags nor public credits confer editorial access. Operations admin remains
superuser-only.

Use `synthos.catalog.authorization.EditorialAccess(request.user)` in editorial
services. Start each search, autocomplete or direct lookup with its filtered
queryset. Do not reuse evaluated querysets across requests or serialize all
fields and relations of a returned model.

```python
access = EditorialAccess(request.user)
projects = access.records(Project, action="edit").filter(title__icontains=term)
access.require_edit(Project, [project_id], changes.keys())
```

- `records()` defaults to `view` (edit or publish access). `edit`, `publish`
  and `withdraw` are independent. Group grants match ownership, not tags;
  shared grants match unowned records only. A named grant covers one record.
- `require_edit` checks every ID and scalar field, rejecting the whole batch
  on denial. Profile and project relationship scopes permit limited edits
  only while a verified link or active assignment exists. `require_create`
  takes a separate owner ID (`None` for shared records). For imports pass
  `importing=True` to both checks: the owner scope needs both `edit` and
  `import_records`, even if granted by different roles.
- `require_links` checks the editable parent and each linked record, not
  permission to change their bodies. Pass all affected IDs, including removals.
  Check affiliations separately with `affiliations()` and
  `require_affiliation_edit`; `edit_affiliations` applies only to that group's
  rows, never the canonical profile. `files()` limits editorial downloads to
  current, non-withdrawn attachments on accessible records.
- `require_publish` checks publishing authority for the record and the selected
  sites. Adding a destination needs `place` there. Omitting a site does not
  withdraw it. `curatable_placements()` limits `curate` to already published
  placements at the granted site. Neither site permission conveys body access.

Pass validated primary keys and field names to checks, not raw request data.
Recheck authorization inside the transaction before committing changes.
The `require_*` methods raise `PermissionDenied`; they do not perform writes,
validate payload values, approve revisions, or replace public projection rules.

### Upgrading editorial grants

Migration `catalog.0003` preserves grant targets and maps existing `editor`,
`publisher` and `curator` keys to `edit`, `publish` and `curate` respectively.
It seeds no roles on a fresh install. Existing code creating grants must pass
an `EditorialRole` instance as `role` or its key as `role_id`. Before rolling
back, back up the database and reconcile custom roles and grants with the old
role/scope combinations. The migration refuses to discard custom definitions.

## Model boundaries

- `synthos.accounts` keeps login accounts separate from public profiles and records verified external identities by issuer and subject. `synthos.catalog` stores affiliations, research areas, projects and their contributors, ordered publication authors, media metadata, and source identifiers.
- One content identity anchors the typed catalog records, revisions, grants, and placements. Addressable models use native UUID keys and explicit prefixes for future API serialization. An empty owning group means shared editorial ownership, not a grant to all groups; public attribution and site placement are separate.
- The catalog holds draft editorial data separately from the approved revision selected for each site. A draft does not move an existing placement. Revision snapshot creation, immutable approval and publication transactions still need workflow services that apply the scoped checks before any editor or public APIs are enabled.
- Own-profile and assigned-project grants do not derive from names, email addresses, affiliation tags, or public project credits. The model stores verified profile links and separate project editing assignments. The scoped editor UI, REST exports, MCP, and build triggers are not enabled yet.

## Authentication

The launch path uses built-in Django authentication and sessions with administrator-provisioned accounts. The current operations admin already uses Django login and remains superuser-only. Scoped editing and account lifecycle checks must land before ordinary editors receive access. Do not enable self-registration or infer editorial grants from login.

Touchstone and Authentik are deferred. The existing external identity model does not activate SSO. If a deployment adds Touchstone later, use a dedicated registration and a verified stable subject; never reuse another service's metadata, certificates or credentials.
