# Synthos — shared publishing backend for ESL and SERG

**Status:** Discovery brief for review · 12 December 2026

Build one publishing backend that the four research groups can use, and launch it with two independent, statically generated SvelteKit sites: ESL (`systems.mit.edu`) and SERG (`strategic.mit.edu`, subject to cutover approval). The backend owns reusable research content and editorial permissions. Each site owns its layout, navigation, branding, and long-lived institutional copy. A record should not need to be entered twice to appear on both sites.

- [Backend requirements and architecture](backend-requirements.md)
- [Use cases and launch checks](use-cases.md)
- [Source findings and migration plan](source-findings.md)

## Proposed brief

**Product:** A small, shared editorial system, not a general-purpose CMS or a research data repository. Use Django, Django REST Framework, and PostgreSQL. Start with a scoped Django admin and add task-specific editorial screens where the standard admin is insufficient. Expose a versioned REST contract to the public sites and an authenticated MCP interface to a limited set of editorial actions. All write surfaces use the same authorization and publishing rules.

**Organization:** Model ESL as the umbrella site, not a fifth research group. Seed System Architecture Group, System Safety and Cybersecurity Group, Strategic Engineering Research Group (SERG), and Systems Engineering Advancement Research Initiative (SEAri) as the proposed editorial scopes. The ESL prototype names four; the live homepage features three, and the archived SEAri site describes a relationship with ESL rather than establishing its current reporting or publishing arrangements. Confirm SEAri's current role and steward before assigning access. Do not replace the other groups' sites at this launch.

**First release:** Publish approved people and affiliations, research areas, projects, publications, and their relationships. Support selected items and directory/catalog views, editorial draft and review (including editing one's own profile and assigned projects with explicit grants), Touchstone login for staff, legacy redirects, and repeatable imports. Ship a personal MCP pilot that can read permitted content and propose bounded draft changes; humans review and publish in the CMS. Keep SERG course descriptions and the initial news block in the frontend unless the editors need to update them independently of a deploy. Keep contact links static; the ESL prototype's simulated form is not a launch commitment.

**Repository boundary:** This directory is for the backend, including data migrations, editorial UI, REST/OpenAPI, MCP adapter, import tools, test fixtures, and deployment/runbooks. The frontend repositories can live separately under the existing GitHub organizations: `esl-web` under [mit-esl](https://github.com/mit-esl) and `serg-web` under [mit-serg](https://github.com/mit-serg) are suggested names. The shared backend lives in [mit-esl/synthos](https://github.com/mit-esl/synthos). The frontends' only required integration is the published API contract; they do not import backend code, read its database, or deploy in lockstep. Either can own its redirect rules at the web edge. The backend keeps import provenance and stable identifiers so those rules can be generated or checked.

## Static-first frontend delivery

Launch with SvelteKit's `adapter-static`: each frontend builds its public HTML from Django's approved REST data and deploys static files. Visitors don't need Django or a Node server to render the page. Publishing in Django queues a rebuild for each affected site automatically, without a code commit; the CMS distinguishes content approved in Django from the revision live on each site. Keep authenticated editing, review, and MCP in Django. For visual review, deploy the same SvelteKit code as a separate, private SSR preview that reads authorized drafts at request time. It can run on lower-availability infrastructure: if it is down, editors can still review changes in Django and publish, and the public sites and their build pipelines are unaffected.

Evaluate Cloudflare Pages first for its deploy hooks and path redirects, subject to MIT hosting and DNS approval. GitHub Pages with a custom Actions workflow is also viable if it meets the same redirect, freshness, and emergency-removal requirements. Neither is a dependency of the content API. Keep request-time SSR for preview only at launch; revisit it for public routes if a feature needs it or measured publishing delays become unacceptable.

## Delivery order

| Stage | Deliverable and exit check |
| --- | --- |
| 0. Confirm and de-risk | Name a steward for each participating group; request authoritative exports and domain access; confirm media/privacy policy; prove Touchstone → Authentik → Django with a pilot identity; prove MCP OAuth with a named client. |
| 1. End-to-end slice | Import a small, reviewed set: a cross-affiliated person, a project with a legacy URL, and a publication with an external coauthor. Publish once; both intended sites rebuild from approved data without a code change and serve the expected HTML. Test that a different group cannot edit the records. |
| 2. Editorial and public launch | Reconcile agreed launch inventory, run review and takedown drills, verify the API contract and automated deployments, drill emergency removal on the chosen host, test redirects and restore, then cut over each domain independently. |
| 3. Delegated editing pilot | If OAuth interoperability and data-handling checks pass, enable MCP for named users and approved clients, first read, then draft-only writes. Public launch should not depend on this pilot. |

## Decisions to make before implementation or cutover

| Decision | Starting recommendation |
| --- | --- |
| Group and site authority | Name one steward/publisher per group and one ESL site curator. Confirm SEAri's participation and whether each group opts particular records into the ESL roll-up. Confirm which data sets are launch blockers. |
| Auth and user lifecycle | Ask MIT IS&T which Touchstone protocol and stable identifier it will provision, who qualifies for access (including affiliates), and how to handle departure and re-linking. Default to named, explicitly granted editors; anyone without an editing grant gets no private content. |
| Migration scope and ownership | Ask the existing maintainers for WordPress, SERG, and bibliography exports before committing to historical completeness. Agree who approves profile fields, sponsor claims, and PDF rights, and who adjudicates duplicates. |
| Editorial workload | Validate draft/review with a group editor and a contributor limited to their own profile and assigned projects. Confirm who verifies profile links, assigns project editors, and reviews self-edits. Keep open self-registration, course/news editing, and a contact form out unless there is an owner and a concrete need. |
| Hosting and delivery | Confirm domain/DNS authority and hosting approval with MIT. Measure publish-to-live latency and verify redirect coverage, build quotas, rollback, and urgent removal (including alternate deployment URLs) before selecting the production host. |
| MCP and operations | Confirm backup and on-call coverage, target agent clients, allowed data those clients can receive, and how quotas and revocation will be operated. Do not promise compatibility with every agent. |

**Success looks like:** editors can maintain records without code or duplicate entry; ESL and SERG can present the same approved information differently; a group or an agent cannot change another group's content without an explicit grant; and legacy citations and links resolve to an approved replacement or a deliberate retirement response.
