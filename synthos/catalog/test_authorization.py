from uuid import uuid4

from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.utils import timezone

import pytest

from .authorization import EditorialAccess
from .models import (
    ContentImage,
    EditorialGrant,
    EditorialRole,
    MediaAsset,
    Person,
    ProfileLink,
    Project,
    ProjectEditingAssignment,
    Publication,
    ResearchArea,
    SitePlacement,
)


def grant(user, role, scope, **target):
    return EditorialGrant.objects.create(
        user=user, role=role, scope=scope, **target
    )


def test_no_implicit_editorial_access(cross_site, admin_user):
    c = cross_site
    for user in [AnonymousUser(), c.ungranted, admin_user]:
        access = EditorialAccess(user)
        assert not access.records().exists()
        assert not access.affiliations().exists()
        assert not access.files().exists()
        assert not access.curatable_placements().exists()
        with pytest.raises(PermissionDenied):
            access.require_create(Project, c.lab.pk, {"title"})
        with pytest.raises(PermissionDenied):
            access.require_publish(c.project.pk, [c.network.pk])


def test_filter_before_search_autocomplete_and_direct_lookup(cross_site):
    c = cross_site
    access = EditorialAccess(c.editor)
    projects = access.records(Project)
    assert list(projects) == [c.project]
    # The legacy project is tagged with the lab but belongs to its partner.
    assert not projects.filter(title__icontains="early").exists()
    assert not projects.filter(slug__istartswith="ear").exists()
    with pytest.raises(Project.DoesNotExist):
        projects.get(pk=c.legacy.pk)
    assert not access.records(action="publish").filter(pk=c.legacy.pk).exists()
    with pytest.raises(PermissionDenied):
        access.records(action="delete")


def test_combined_role_still_needs_explicit_placement_authority(cross_site):
    c = cross_site
    access = EditorialAccess(c.editor)
    access.require_edit(Project, [c.project.pk], {"title", "summary"})
    access.require_publish(c.project.pk, [c.network.pk, c.lab_site.pk])
    assert not access.records(action="withdraw").exists()
    assert not access.curatable_placements().exists()
    # An empty placement row is not permission to start publishing there.
    SitePlacement.objects.create(site=c.network, record=c.area)
    with pytest.raises(PermissionDenied):
        access.require_publish(c.area.pk, [c.lab_site.pk, c.network.pk])
    place = EditorialRole.objects.create(key="destination", place=True)
    grant(c.editor, place, "site", site=c.network)
    access.require_publish(c.area.pk, [c.network.pk])
    with pytest.raises(PermissionDenied):
        access.require_publish(c.legacy.pk, [c.network.pk])
    with pytest.raises(PermissionDenied):
        access.require_publish(c.project.pk, [])


def test_named_publisher_does_not_inherit_powers_from_other_grants(cross_site):
    c = cross_site
    access = EditorialAccess(c.publisher)
    writer = EditorialRole.objects.get(key="editor")
    grant(c.publisher, writer, "record", record=c.paper)
    access.require_edit(Publication, [c.paper.pk], {"abstract"})
    access.require_publish(c.project.pk, [c.network.pk])
    with pytest.raises(PermissionDenied):
        access.require_publish(c.paper.pk, [c.network.pk])
    with pytest.raises(PermissionDenied):
        access.require_edit(Project, [c.project.pk], {"summary"})
    with pytest.raises(PermissionDenied):
        access.require_create(Project, c.lab.pk, {"title"})
    assert not access.records(action="withdraw").exists()
    role = EditorialRole.objects.create(key="withdrawal", withdraw=True)
    grant(c.publisher, role, "record", record=c.paper)
    assert access.records(action="withdraw").get().pk == c.paper.pk


def test_curator_sees_only_published_placements_not_record_bodies(cross_site):
    c = cross_site
    access = EditorialAccess(c.curator)
    SitePlacement.objects.create(site=c.network, record=c.area)
    placements = access.curatable_placements()
    assert set(placements.values_list("site_id", flat=True)) == {c.network.pk}
    assert placements.filter(record=c.paper).exists()
    assert not placements.filter(record=c.area).exists()
    assert not access.records().exists()
    with pytest.raises(PermissionDenied):
        access.require_publish(c.project.pk, [c.network.pk])


def test_personal_grants_require_current_links_and_allowed_fields(cross_site):
    c = cross_site
    access = EditorialAccess(c.contributor)
    access.require_edit(Person, [c.person.pk], {"bio", "public_email"})
    access.require_edit(Project, [c.project.pk], {"body", "summary"})
    with pytest.raises(PermissionDenied):
        access.require_edit(Person, [c.person.pk], {"bio", "title"})
    with pytest.raises(PermissionDenied):
        access.require_edit(Project, [c.project.pk], {"status"})
    with pytest.raises(PermissionDenied):
        access.require_edit(Project, [c.legacy.pk], {"summary"})
    with pytest.raises(PermissionDenied):
        access.require_publish(c.project.pk, [c.network.pk])
    # Even a broader bundle cannot escape a relationship scope.
    EditorialRole.objects.filter(key="editor").update(
        publish=True, withdraw=True
    )
    assert not access.records(action="publish").exists()
    assert not access.records(action="withdraw").exists()
    ProfileLink.objects.filter(user=c.contributor).delete()
    assert not access.records(Person).exists()
    assert access.records(Project).get() == c.project
    ProjectEditingAssignment.objects.filter(user=c.contributor).update(
        revoked_at=timezone.now()
    )
    assert not access.records().exists()
    with pytest.raises(PermissionDenied):
        access.require_edit(Project, [c.project.pk], {"summary"})


def test_full_and_limited_grants_cannot_be_combined_across_rows(cross_site):
    c = cross_site
    access = EditorialAccess(c.contributor)
    grant(
        c.contributor,
        EditorialRole.objects.get(key="lead"),
        "group",
        group=c.partner,
    )
    ids = [c.project.pk, c.legacy.pk]
    assert set(access.records(Project, action="edit")) == {c.project, c.legacy}
    access.require_edit(Project, ids, {"summary"})
    access.require_edit(Project, [c.legacy.pk], {"status"})
    with pytest.raises(PermissionDenied):
        access.require_edit(Project, ids, {"status"})
    with pytest.raises(PermissionDenied):
        access.require_publish(c.project.pk, [c.network.pk])


def test_recheck_current_ownership_role_grant_and_account(
    cross_site, django_user_model
):
    c = cross_site
    access = EditorialAccess(c.editor)
    Project.objects.filter(pk=c.project.pk).update(owning_group=c.partner)
    assert not access.records(Project).exists()
    EditorialRole.objects.filter(key="lead").update(publish=False)
    assert not access.records(action="publish").exists()
    assert access.records(Person, action="edit").exists()
    django_user_model.objects.filter(pk=c.editor.pk).update(is_active=False)
    assert not access.records().exists()
    contributor = EditorialAccess(c.contributor)
    assert contributor.records().exists()
    EditorialGrant.objects.filter(user=c.contributor).delete()
    assert not contributor.records().exists()


def test_affiliation_rights_do_not_confer_profile_or_other_group_access(
    cross_site,
):
    c = cross_site
    role = EditorialRole.objects.create(key="liaison", edit_affiliations=True)
    grant(c.ungranted, role, "group", group=c.partner)
    access = EditorialAccess(c.ungranted)
    own = c.person.affiliations.get(group=c.partner)
    other = c.person.affiliations.get(group=c.lab)
    assert access.affiliations().get() == own
    access.require_affiliation_edit(c.person.pk, own.pk, {"title", "ends_on"})
    assert not access.records(Person).exists()
    for person_id, row, field in [
        (c.person.pk, own, "group_id"),
        (c.person.pk, other, "title"),
        (uuid4(), own, "title"),
    ]:
        with pytest.raises(PermissionDenied):
            access.require_affiliation_edit(person_id, row.pk, {field})


def test_nested_links_require_parent_and_all_targets(cross_site):
    c = cross_site
    access = EditorialAccess(c.editor)
    access.require_links(Publication, c.paper.pk, "projects", [c.project.pk])
    with pytest.raises(PermissionDenied):
        access.require_links(
            Publication, c.paper.pk, "projects", [c.project.pk, c.legacy.pk]
        )
    with pytest.raises(PermissionDenied):
        access.require_links(Project, c.legacy.pk, "people", [c.person.pk])
    with pytest.raises(PermissionDenied):
        access.require_links(
            Project, c.project.pk, "placements", [c.network.pk]
        )
    with pytest.raises(PermissionDenied):
        EditorialAccess(c.contributor).require_links(
            Project, c.project.pk, "people", [c.person.pk]
        )


def test_create_and_import_require_matching_owner_permissions(cross_site):
    c = cross_site
    access = EditorialAccess(c.editor)
    fields = {"slug", "title"}
    access.require_create(Project, c.lab.pk, fields)
    for owner_id in [None, c.partner.pk]:
        with pytest.raises(PermissionDenied):
            access.require_create(Project, owner_id, fields)
    with pytest.raises(PermissionDenied):
        access.require_create(Project, c.lab.pk, fields | {"owning_group"})
    importer = EditorialRole.objects.create(key="loader", import_records=True)
    grant(c.editor, importer, "group", group=c.partner)
    with pytest.raises(PermissionDenied):
        access.require_create(Project, c.lab.pk, fields, importing=True)
    assert not access.records(action="import").exists()
    grant(c.editor, importer, "group", group=c.lab)
    access.require_create(Project, c.lab.pk, fields, importing=True)
    access.require_edit(Project, [c.project.pk], {"title"}, importing=True)
    with pytest.raises(PermissionDenied):
        access.require_edit(Project, [c.legacy.pk], {"title"}, importing=True)


def test_shared_scope_is_not_a_wildcard(cross_site):
    c = cross_site
    shared = Project.objects.create(slug="common", title="Common")
    grant(c.ungranted, EditorialRole.objects.get(key="lead"), "umbrella")
    access = EditorialAccess(c.ungranted)
    assert access.records(Project).get() == shared
    assert (
        not EditorialAccess(c.editor).records().filter(pk=shared.pk).exists()
    )
    access.require_create(Project, None, {"title"})
    with pytest.raises(PermissionDenied):
        access.require_create(ResearchArea, None, {"title"})


def test_bulk_or_unrecognized_fields_fail_closed(cross_site):
    c = cross_site
    access = EditorialAccess(c.editor)
    for ids in [[], [c.project.pk, c.legacy.pk], [c.project.pk, uuid4()]]:
        with pytest.raises(PermissionDenied):
            access.require_edit(Project, ids, {"title"})
    for field in ["owning_group_id", "people", "image", "placements", "pk"]:
        with pytest.raises(PermissionDenied):
            access.require_edit(Project, [c.project.pk], {"title", field})


def test_private_media_requires_current_attachment_and_record_access(
    cross_site,
):
    c = cross_site
    image = MediaAsset.objects.create(
        label="Headshot", kind="image", file="photo.jpg"
    )
    ContentImage.objects.create(
        record=c.person, asset=image, alt_text="Portrait"
    )
    access = EditorialAccess(c.contributor)
    assert access.files().get() == image
    assert not EditorialAccess(c.curator).files().exists()
    assert (
        EditorialAccess(c.editor).files().get(pk=c.paper.pdf.pk) == c.paper.pdf
    )
    ProfileLink.objects.filter(user=c.contributor).delete()
    assert not access.files().exists()
    MediaAsset.objects.filter(pk=image.pk).update(visibility="withdrawn")
    Publication.objects.filter(pk=c.paper.pk).update(pdf=None)
    assert not EditorialAccess(c.editor).files().exists()
