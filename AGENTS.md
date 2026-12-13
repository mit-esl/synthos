# Agent instructions

This repository contains the shared Django backend and its Zensical documentation. Groups, labs and organizations share the catalog; each site has its own frontend. Never hard-code deployment identities, hosts or seed data. Read the [development process](docs/development-process.md) and [local setup](docs/backend-development.md) before changing the backend.

## GitHub workflow

- Start with the issue and a verifiable outcome. Triage metadata is optional. Use GitHub’s native Type and Priority, not labels, for classification and urgency. Reserve project labels for area and external coordination. See the [triage guide](docs/issue-triage.md) when they help. Do not invent metadata or require a milestone for routine work. Work on one branch per issue or independently reviewable slice: `<type>/<issue>-<kebab-summary>`, for example `feat/42-site-export` or `fix/105-scope-leak`.
- Before starting an issue, [claim it](docs/development-process.md#claim-the-issue) for the requesting user. Confirm their GitHub login, then check the live issue state, status, assignees and linked PRs before changing anything. If anyone else is assigned, the issue is blocked, closed or in review, or the identity or status is unclear, stop and ask the user how to proceed. Never take over or reset work silently.
- For an available issue, assign the user and set GitHub’s native status to **In progress** before branching or coding. Apply only missing changes and verify both values. If the update fails or conflicts, report the current state and ask for guidance. No separate approval is needed for an uncontested claim.
- Start from a current `main`; never commit directly to protected `main`. Keep unfamiliar uncommitted changes intact. If the issue number is missing, don't invent one; get the issue or maintainer approval for an exception before branching.
- Use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) for commits and PR titles. Use `Closes #42` in a PR that completes the issue, or `Refs #42` for a partial change. Preserve `Changelog:` trailers in the final squash message; see the development process for their syntax. Versions and the day-grouped changelog are generated from Git with `make changelog`, not committed.
- When opening a PR (including a draft), assign it to the user opening it and copy the primary issue’s milestone if present. Otherwise leave the milestone unset. Verify both on GitHub; ask before overwriting conflicting metadata or guessing which issue is primary.
- Non-maintainer PRs need maintainer approval. Maintainers may merge their own PRs once the required checks pass and review conversations are resolved. Use GitHub squash merges only; never fast-forward or rebase-merge to `main`.
- Commit coherent, tested changes locally as you work. Verify the issue branch and review the staged diff first.
- **Initial push:** Explicit authorization to open a PR (including a draft) also authorizes the initial push of its issue branch to `origin`. Verify the branch does not already exist on `origin`, push it under the same name, then open the PR. If PR creation fails, report the failure and retry PR creation without pushing again.
- **Subsequent pushes:** Before each push, verify that the matching branch on `origin` is the head of an open GitHub PR (including a draft). If no PR is open or its status cannot be verified, keep commits local.
- Never push directly to `main` or force-push. If the upstream differs or a push is rejected, stop and ask.
- Opening issues or PRs, merging, tagging, releasing, and changing repository settings still require explicit authorization.

## Backend conventions

- Use the uv lockfile, the Ruff rule baseline (79 characters), and pytest with pytest-django. Keep behavioral tests and fixtures in the owning app; cover denied access as well as successful actions.
- Give externally addressable models an explicit UUID-backed `ResourceIDField` prefix. Use translatable Django labels, explicit `related_name` values, and list-valued admin options. Use `adminutils.ModelAdmin` for catalog admin pages. Do not bypass scoped authorization by exposing the bootstrap admin to ordinary editors.
- Generate migrations with `python manage.py makemigrations`; commit them with the models and tests. Do not edit migrations already applied outside local development. Review data migrations for safe upgrades, rollback, and deployment order.
- Use synthetic test data. Do not commit secrets, private drafts, production data, database files, or built artifacts. Use `.artifacts/` for generated outputs.

## Before handing off

- Run `make backend-check docs-check` with a disposable PostgreSQL instance. With Compose, run `docker compose run --rm test` for pytest and `make lint docs-check` on the host; check migration drift separately.
- Report which checks passed, what was not run, and any migration, compatibility, or operational follow-up. Keep user-facing docs aligned with the change; don't hand-edit generated release metadata in normal PRs.
