# Issues and labels

**A useful issue is enough.** Explain who needs what, why it matters and how to verify the result. For a bug, include a reproduction, the actual result and the expected result. A single sentence can be enough. Don't wait for triage to start work. Labels, milestones, dependencies and use cases are optional, not CI inputs or release requirements.

Example: “Filtering the directory by two groups lists a shared member twice. Show one entry with both affiliations, and add a regression test.” That can go straight to a `fix/<number>-deduplicate-members` branch and a `fix(catalog): list shared members once` PR. See the [development process](development-process.md) for checks, trailers and delivery.

## When to use labels

Choose a **type** if it helps someone find the work. Add an **area** if ownership would otherwise be unclear. A priority or an external coordination label is useful only if it changes what someone does next. Anyone triaging an issue, including an agent, should preserve the reporter's intent; ask rather than guessing about urgency or ownership. Don't duplicate the same classification with GitHub's stock `bug` or `enhancement` labels.

| Type | Use for | Likely commit or PR type |
| --- | --- | --- |
| `type:feature` | New behavior for an editor, consumer or operator | `feat` |
| `type:bug` | Existing behavior fails an expectation | `fix` |
| `type:chore` | Maintenance, tooling, documentation or cleanup | `chore`, `build`, `ci`, `docs` or `refactor` |
| `type:spike` | Answer a specific question; record a decision, evidence and next step | Often `docs`; a decision in the issue may need no commit |
| `type:acceptance` | Verify a scenario across components and attach evidence | `test` for automated coverage, `docs` for a runbook, or no commit |

The issue describes **why**; the commit describes **what changed**. For example, a bug may involve a `test` commit before the `fix` commit. Choose the squash title for the overall change. A useful area can become the optional Conventional Commit scope, as in `fix(api): exclude withdrawn files`. No label dictates the title, changelog or version.

| Area | Use for |
| --- | --- |
| `area:identity` | Sign-in, account linking and session lifecycle |
| `area:authorization` | Grants, assignments, ownership and access checks |
| `area:editorial` | Drafts, review, approvals, curation and audit |
| `area:catalog` | People, affiliations, projects, publications and relationships |
| `area:api` | REST, OpenAPI, projections and snapshot exports |
| `area:media` | Uploads, rights, controlled delivery and removal |
| `area:delivery` | Site rebuilds, deployment verification and recovery |
| `area:migration` | Legacy data, reconciliation and redirect manifests |
| `area:infrastructure` | GitHub, runtime, observability and backups |
| `area:preview` | Private visual previews |
| `area:mcp` | Personal agent connections and tools |

Use at most one priority: `priority:P0` for an active incident such as exposure, outage or data loss (escalate immediately and privately); `priority:P1` for a critical blocker or next-up work; `priority:P2` for normal planned work; `priority:P3` for deferrable improvements. No priority is fine. An unlabeled issue is not automatically low priority.

Use `external:mit` for institutional services or policy decisions, `external:frontend` for a site maintainer or consumer contract, and `external:steward` for content-owner decisions. Say what is needed and from whom in the issue. These labels don't necessarily mean the work is blocked. If a specific issue prevents completion, use GitHub's **Blocked by** relationship. Remove a coordination label when the handoff is complete.

## Reading the initial backlog

The seven milestones group the initial implementation, not software versions or a required sequence of releases. Use the GitHub issue number, not the original draft key, in branches and PRs. Use live issue state and dependency links for scheduling. The initial ready set was #1–#5 and #7. The public launch gate is #42. Preview is conditional; the agent pilot is separate.

| Milestone | Initial issues | Outcome |
| --- | --- | --- |
| M1 — Foundations | #1–#7 | Stewardship, identity provisioning, hosting and fixtures |
| M2 — Editorial core | #8–#18 | Verified access, review and scoped editing |
| M3 — Catalog and API | #19–#27 | Shared catalog and approved public contract |
| M4 — Publishing pipeline | #28–#35 | Delivery, removal and recovery controls |
| M5 — Migration and launch | #36–#42 | Reconciliation, redirects and site-specific sign-off |
| M6 — Private preview | #43–#44 | Optional revision previews and outage fallback |
| M7 — MCP pilot | #45–#47 | Gated, revocable delegated editing |

For work tied to the [launch scenarios](use-cases.md), **Dependency of** means the issue supplies part of a scenario. **Completes** means it owns the end-to-end evidence, including any frontend or operator checks. **Requires** means the scenario must already pass before the dependent work can finish. For example, #10 supplies access checks for UC-06, #16 verifies UC-06, and #17 requires UC-06. Finishing a prerequisite does not complete the scenario.

| Scenario | Acceptance issue | Scenario | Acceptance issue |
| --- | --- | --- | --- |
| UC-01 Organization discovery | #32 | UC-08 Import and redirects | #40 |
| UC-02 Lab discovery | #33 | UC-09 Takedown | #34 |
| UC-03 Shared affiliations | #26 | UC-10 Release and recovery | #41 |
| UC-04 Project publication | #31 | UC-11 Own profile | #17 |
| UC-05 Curation | #27 | UC-12 Assigned projects | #18 |
| UC-06 Onboarding and revocation | #16 | UC-13 Private preview | #44 |
| UC-07 Agent pilot | #47 | | |

Keep future fixes in ordinary issues. Add a milestone only for a coordinated outcome, a use case only for a durable multi-step behavior, and a dependency only when it actually constrains delivery.
