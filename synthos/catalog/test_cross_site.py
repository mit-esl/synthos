"""Contract for the shared, synthetic cross-site acceptance scenario."""

from pathlib import Path

from django.urls import reverse

import pytest

from .models import (
    ContentRevision,
    EditorialGrant,
    MediaAsset,
    Project,
    SitePlacement,
)


def test_shared_records_and_site_specific_placements(cross_site):
    c = cross_site
    shared = {c.person.pk, c.project.pk, c.paper.pk}
    for site, exclusive in [(c.lab_site, c.area), (c.network, c.legacy)]:
        placements = SitePlacement.objects.all().published().filter(site=site)
        visible = set(placements.values_list("record_id", flat=True))
        assert visible == shared | {exclusive.pk}
    assert c.lab in c.legacy.groups.all()
    assert c.legacy.owning_group == c.partner
    assert c.legacy.sources.get().url.endswith("/projects.php?id=17")
    assert c.legacy.start_year == 2016
    assert c.legacy.started_on is None
    assert c.legacy.end_year is None
    assert c.legacy.ended_on is None
    assert c.legacy.status == Project.Status.UNKNOWN


def test_shared_citation_has_external_credit_but_private_file(
    cross_site, tmp_path
):
    c = cross_site
    groups = {c.lab, c.partner}
    assert {a.group for a in c.person.affiliations.all()} == groups
    assert set(c.paper.groups.all()) == groups
    assert c.paper.projects.get() == c.project
    assert c.paper.areas.get() == c.project.areas.get() == c.area
    assert c.paper.year == 2025
    assert c.paper.published_on is None
    assert list(c.paper.authors.values_list("display_name", "person_id")) == [
        ("A. Example", c.person.pk),
        ("External Coauthor", None),
    ]
    assert c.paper.pdf.visibility == MediaAsset.Visibility.PRIVATE
    path = Path(c.paper.pdf.file.path)
    assert path.is_relative_to(tmp_path)
    assert path.is_file()


def test_same_actor_approval_and_later_draft_on_both_sites(cross_site):
    c = cross_site
    assert c.draft.state == ContentRevision.State.DRAFT
    assert c.draft.created_by == c.contributor
    published = c.project.revisions.get(state=ContentRevision.State.APPROVED)
    assert published.created_by == published.reviewed_by == c.editor
    assert published.number < c.draft.number
    assert "summary" not in published.data
    for site in (c.lab_site, c.network):
        placement = site.placements.published().get(record=c.project)
        assert placement.published_revision == published


def test_scoped_grants_and_verified_relationships(cross_site):
    c = cross_site
    # Test the configured grants, not a second implementation of policy.
    grants = EditorialGrant.objects.values_list(
        "user_id", "role", "scope", "group_id", "record_id", "site_id"
    )
    assert set(grants) == {
        (c.editor.pk, "editor", "group", c.lab.pk, None, None),
        (c.editor.pk, "publisher", "group", c.lab.pk, None, None),
        (c.publisher.pk, "publisher", "record", None, c.project.pk, None),
        (c.curator.pk, "curator", "site", None, None, c.network.pk),
        (c.contributor.pk, "editor", "own_profile", None, None, None),
        (c.contributor.pk, "editor", "assigned_projects", None, None, None),
    }
    assert c.person.account_link.user == c.contributor
    assignment = c.project.editing_assignments.get(revoked_at__isnull=True)
    assert assignment.user == c.contributor
    assert c.legacy.contributors.get().person == c.person
    assert not c.legacy.editing_assignments.exists()


@pytest.mark.parametrize(
    "actor", ["editor", "publisher", "curator", "contributor", "ungranted"]
)
def test_editorial_accounts_cannot_use_operations_admin(
    cross_site, client, actor
):
    user = getattr(cross_site, actor)
    assert user.is_active
    assert not user.is_superuser
    assert not user.external_identities.exists()
    client.force_login(user)
    response = client.get(reverse("admin:catalog_project_changelist"))
    assert response.status_code == 302
    assert response.url.startswith(reverse("admin:login"))
