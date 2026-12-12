# Synthos — shared publishing for groups, labs and organizations

**Status:** Discovery brief for review · 12 December 2026

Synthos lets independent editorial teams maintain shared records and publish them to any number of websites. A lab can run its own site, contribute to an organization-wide directory and collaborate with a group at another institution without copying profiles or citations. Each website controls its layout, navigation, branding and permanent institutional copy.

- [Backend requirements and architecture](backend-requirements.md)
- [Use cases and launch checks](use-cases.md)
- [Source findings and migration plan](source-findings.md)
- [Development process](development-process.md) and [issue triage](issue-triage.md)

## Proposed brief

**Product:** A small, shared editorial system, not a general-purpose CMS or a research data repository. Use Django, Django REST Framework, and PostgreSQL. Start with a scoped Django admin and add task-specific editorial screens where the standard admin is insufficient. Expose a versioned REST contract to the public sites and an authenticated MCP interface to a limited set of editorial actions. All write surfaces use the same authorization and publishing rules.

**Organization:** A group is an editorial unit: a lab, research team or partner organization. A site is a destination, not a grant or an organizational boundary. A joint project has one accountable steward, multiple participants and a separate placement for each site. Cross-organization attribution never grants editing or publishing rights. A central team can steward shared records; independent organizations needing separate editorial authority should each have an explicit group. This is a shared catalog, not isolated tenants.

**First release:** Publish approved people and affiliations, research areas, projects, publications, and their relationships. Support selected items and directory/catalog views, editorial draft and review (including editing one's own profile and assigned projects with explicit grants), Touchstone login for staff, legacy redirects, and repeatable imports. A separate, optional MCP pilot can read permitted content and propose bounded draft changes; humans review and publish in the CMS. Keep course descriptions, news and contact links in the frontend unless their owners require editorial updates.

**Repository boundary:** This directory is for the backend, including data migrations, editorial UI, REST/OpenAPI, MCP adapter, import tools, test fixtures, and deployment/runbooks. Site teams maintain their own frontend repositories. Their only required integration is the published API contract; they do not import backend code, read its database, or deploy in lockstep. Each can own its redirect rules at the web edge. The backend keeps import provenance and stable identifiers so those rules can be generated or checked.

## Static-first frontend delivery

Launch with SvelteKit's `adapter-static`: each frontend builds its public HTML from Django's approved REST data and deploys static files. Visitors don't need Django or a Node server to render the page. Publishing in Django queues a rebuild for each affected site automatically, without a code commit; the CMS distinguishes content approved in Django from the revision live on each site. Keep authenticated editing, review, and MCP in Django. For visual review, deploy the same SvelteKit code as a separate, private SSR preview that reads authorized drafts at request time. It can run on lower-availability infrastructure: if it is down, editors can still review changes in Django and publish, and the public sites and their build pipelines are unaffected.

Evaluate Cloudflare Pages first for its deploy hooks and path redirects, subject to MIT hosting and DNS approval. GitHub Pages with a custom Actions workflow is also viable if it meets the same redirect, freshness, and emergency-removal requirements. Neither is a dependency of the content API. Keep request-time SSR for preview only at launch; revisit it for public routes if a feature needs it or measured publishing delays become unacceptable.

## Delivery order

| Stage | Deliverable and exit check |
| --- | --- |
| 0. Confirm and de-risk | Name a steward for each participating group; request authoritative exports and domain access; confirm media/privacy policy; prove Touchstone → Authentik → Django with a pilot identity; prove MCP OAuth with a named client. |
| 1. End-to-end slice | Import a small, reviewed set: a cross-affiliated person, a project with a legacy URL, and a publication with an external coauthor. Publish once; all intended sites rebuild from approved data without a code change and serve the expected HTML. Test that a different group cannot edit the records. |
| 2. Editorial and public launch | Reconcile agreed launch inventory, run review and takedown drills, verify the API contract and automated deployments, drill emergency removal on the chosen host, test redirects and restore, then cut over each domain independently. |
| 3. Delegated editing pilot | If OAuth interoperability and data-handling checks pass, enable MCP for named users and approved clients, first read, then draft-only writes. Public launch should not depend on this pilot. |

## Decisions to make before implementation or cutover

| Decision | Starting recommendation |
| --- | --- |
| Group and site authority | Name a steward for each group and a curator for each site. Confirm which records may appear on shared sites and which data sets are launch blockers. |
| Auth and user lifecycle | Ask MIT IS&T which Touchstone protocol and stable identifier it will provision, who qualifies for access (including affiliates), and how to handle departure and re-linking. Default to named, explicitly granted editors; anyone without an editing grant gets no private content. |
| Migration scope and ownership | Ask the existing maintainers for WordPress, legacy site and bibliography exports before committing to historical completeness. Agree who approves profile fields, sponsor claims, and PDF rights, and who adjudicates duplicates. |
| Editorial workload | Validate draft/review with a group editor and a contributor limited to their own profile and assigned projects. Confirm who verifies profile links, assigns project editors, and reviews self-edits. Keep open self-registration, course/news editing, and a contact form out unless there is an owner and a concrete need. |
| Hosting and delivery | Confirm domain/DNS authority and hosting approval with MIT. Measure publish-to-live latency and verify redirect coverage, build quotas, rollback, and urgent removal (including alternate deployment URLs) before selecting the production host. |
| MCP and operations | Confirm backup and on-call coverage, target agent clients, allowed data those clients can receive, and how quotas and revocation will be operated. Do not promise compatibility with every agent. |

**Success looks like:** editors can maintain records without code or duplicate entry; different sites can present the same approved information differently; a group or an agent cannot change another group's content without an explicit grant; and legacy citations and links resolve to an approved replacement or a deliberate retirement response.
