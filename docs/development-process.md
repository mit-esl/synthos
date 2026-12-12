# Development process

**Routine change:** Open an issue describing the problem and a way to verify the result. Claim it, branch from `main`, make the change, run checks and open a PR that links the issue. Squash merge after review. CI publishes a versioned image; deploy that image by digest through the environment's rollout process and verify it. A merge is not proof that a deployment succeeded.

No milestone, label, new use case, release PR or manual version bump is required. See [issues and labels](issue-triage.md) for optional triage and the initial launch plan. This repository owns the Django backend and its docs. Link frontend work only when a site needs to change.

## 1. Start with an issue

- Open a GitHub issue before starting a feature, fix, or maintenance change. Describe the outcome or bug, acceptance criteria, and any migration, privacy, or deployment risk. For bugs, include reproduction steps and expected vs. actual behavior.
- Keep an issue small enough to review. Split large initiatives when necessary; add a milestone only if it helps coordinate them. Don't put secrets, unpublished drafts, production data, or personal identifiers in issues, screenshots, or fixtures. Report suspected security issues privately to the maintainers.

### Claim the issue

Before branching or coding, check the issue on GitHub. Claiming work is separate from optional triage.

1. Identify the person doing the work. If you're working directly, assign yourself. An agent assigns the **requesting user**, not a bot or service account. Use `gh api user --jq .login` to check the active account. If it is unclear which login represents the user, ask first.
2. Read the current assignees, open/closed state, native status, blockers and linked PRs **before either update**. If another person is assigned (even alongside you), the issue is blocked, closed, in review or already has a PR under review, pause. Report the issue number and conflict and ask whether to coordinate, resume or leave it alone. Do not remove assignees, reopen the issue or move it backward without direction.
3. For an open, available issue in **Backlog** or **Ready**, assign the user and set the native issue status to **In progress**. Do not add a status label or require a project board. If already assigned to that user, change only the status. If already in progress with that user, continue without an update. If in progress without a clear owner, ask first.
4. Verify both values on GitHub. If you cannot inspect or update the issue, or the result differs from what you expected, stop and ask for guidance. Report any partial update rather than overwriting a concurrent change.

This is a start-of-work check, not a reason to move an issue back to **In progress** every time someone responds to PR feedback.

## 2. Branch and commit

Use `<type>/<issue>-<kebab-summary>`, where `issue` is the numeric issue number in this repository, without `#`. Use a short lowercase slug. Examples: `feat/42-site-export`, `fix/105-scope-leak`, `docs/81-touchstone-runbook`, and `chore/96-update-ruff`. Use a separate branch and PR for each issue or each independently reviewable slice of a larger issue.

```bash
git fetch origin
git switch -c feat/42-site-export origin/main
git commit -m "feat(export): add per-site catalog snapshots"
```

Use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/): `type(scope): imperative summary`. Allowed types are `feat`, `fix`, `docs`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `style`, and `revert`. The optional scope identifies a subsystem, starts with a lowercase letter or digit, and may also contain dots, underscores, slashes, and hyphens. Mark a breaking change with `!` before the colon and add a `BREAKING-CHANGE:` trailer explaining the impact and migration. CI checks the PR title and body before merge and the actual commit on `main` before publishing.

## 3. Verify and open a pull request

Run `make backend-check docs-check` against a development PostgreSQL instance. If using Compose, run `make lint docs-check` on the host, `docker compose run --rm test` for pytest, and `docker compose run --rm test python manage.py makemigrations --check --dry-run` to check migration drift. See [local setup](backend-development.md) for environment variables. Exercise migration upgrades from the previous schema when existing data is affected.

- Target `main`. In the PR body, use `Closes #42` only when the PR satisfies the issue; use `Refs #42` for partial work. [Use `OWNER/REPO#42` for an issue in another repository](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue).
- Assign the PR to its author, including for drafts. Copy the primary issue’s milestone if it has one; otherwise leave the PR milestone blank. Do not create a milestone just for the PR. With the GitHub CLI, use `gh pr create --assignee @me` and add `--milestone "<title>"` only when applicable. Verify the result with `gh pr view --json author,assignees,milestone`. If the primary issue is unclear or existing values conflict, ask before changing them.
- Summarize the change and why it was made. List the checks run, release-note impact, and any API compatibility, migration, rollout, or rollback considerations. Link other PRs if they need coordinated deployment. Open a draft PR for work that is not ready to merge.
- Non-maintainer PRs need approval from a maintainer. Maintainers can merge their own PRs without a second reviewer. Everyone must pass **Commit message**, **Backend (PostgreSQL)**, and **Docs**, and resolve review conversations.
- Use GitHub's squash merge with the PR title and description, preserving the trailers. GitHub automatically deletes the merged remote branch. No fast-forward or rebase merges to `main`: a feature branch's commits must not be replayed onto `main`. Squashing creates one new commit for the PR.

## 4. Supply changelog fragments

Put fragments at the **end** of the PR description so they become Git trailers in the merge or squash commit. Separate the final trailer block from the rest of the description with a blank line. Write one plain-text `Changelog: <summary>` trailer per notable change, with no bullet, code fence, or heading. Use one `Changelog: skip` for changes that do not need a user-facing note; never mix `skip` with notes. Leave issue references and rollout details above the trailer block. Do not include private data or secrets in fragments.

For example, the final squash message could be:

```text
feat(export)!: return approved per-site snapshots

Closes #42

BREAKING-CHANGE: Frontends must migrate from the draft export URL.
Changelog: Editors can export an approved snapshot for each site.
Changelog: Frontends must migrate off the legacy export URL.
```

Run `make changelog` in a full clone to generate `.artifacts/release/changelog.md` and `.artifacts/release/version.txt` for the checked-out commit. To choose another ref, run `python3 -m synthos.release_metadata --ref main`. The changelog follows first-parent history, grouping notes by the UTC commit day, newest day first. It rejoins continuation lines in the final trailer block, including unindented lines produced by GitHub’s squash merge. It uses the commit subject for older commits without trailers. Never commit the generated files.

## 5. Deliver each main commit

Versions use [Calendar Versioning](https://calver.org/): `YYYY.MM.DD.N`, where the date is the commit's UTC committer date and `N` is its first-parent commit count. For example, the 73rd commit could be `2026.12.12.73`. Multiple commits on the same day have different suffixes, and rerunning the same commit gives the same version. There is no source version bump or release PR.

After CI passes for a push to `main`, Actions builds and publishes `ghcr.io/<owner>/<repo>:<version>`. It does not create Git tags or GitHub Releases. The image records the source commit in its OCI revision label and ships the same files generated locally by `make changelog`, under `/app/.artifacts/release/`. A rerun can republish the same container tag, so deploy by digest when the exact image matters. The pipeline publishes an image, not a deployment; coordinate API changes with affected site owners and document migration, smoke checks, and rollback before a risky rollout.

To look up a version, run `make changelog` and open `.artifacts/release/versions.tsv`. It lists the 12-character SHA, full SHA, and CalVer for every first-parent commit, including commits that have no changelog note. Use the full SHA if a short prefix is ambiguous. This is a reproducible version index, not a record of which images were published or deployed.

## GitHub repository setup

Use `main` as the default branch. Enable squash merges only, choose **Pull request title and description** as the default squash message, and auto-delete merged branches. Where the repository plan supports them, configure two [rulesets for `main`](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository) after CI checks are available:

1. **Always required:** Require a PR, passing **Commit message**, **Backend (PostgreSQL)**, and **Docs** checks, and resolved review conversations. Block force pushes and branch deletion. Do not grant maintainers bypass on this ruleset.
2. **Maintainer approval:** Add a `.github/CODEOWNERS` rule covering `*` with the actual GitHub maintainer team, which must have write access. Require a Code Owner review. Give only that team **For pull requests only** bypass on this second ruleset so it can self-merge without disabling the checks.

Make sure the repository's Actions token can publish the GHCR package; it only needs read access to repository contents. These settings need to be applied on the remote; they are not activated by committing the workflow.
