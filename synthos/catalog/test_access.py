from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone

import pytest

from .models import (
    EditorialGrant,
    EditorialRole,
    ProfileLink,
    ProjectEditingAssignment,
)


@pytest.fixture()
def users(django_user_model, db):
    return (
        django_user_model.objects.create_user(username="contributor"),
        django_user_model.objects.create_user(username="verifier"),
    )


def test_scoped_grants_allow_editor_on_one_record_and_publisher_on_another(
    users, project, person
):
    contributor, _ = users
    editor = EditorialRole.objects.create(key="writer", edit=True)
    publisher = EditorialRole.objects.create(key="approver", publish=True)
    EditorialGrant.objects.create(
        user=contributor, role=editor, scope="record", record=project
    )
    EditorialGrant.objects.create(
        user=contributor, role=publisher, scope="record", record=person
    )
    assert contributor.editorial_grants.get(record=project).role == editor
    assert contributor.editorial_grants.get(record=person).role == publisher


@pytest.mark.parametrize(
    ("scope", "with_group"),
    [
        ("group", False),
        ("record", False),
        ("site", False),
        ("record", True),
        ("own_profile", True),
        ("assigned_projects", True),
        ("unknown", False),
    ],
)
def test_database_rejects_invalid_grant_targets(users, lab, scope, with_group):
    role = EditorialRole.objects.create(key="writer", edit=True)
    with pytest.raises(IntegrityError), transaction.atomic():
        EditorialGrant.objects.create(
            user=users[0],
            role=role,
            scope=scope,
            group=lab if with_group else None,
        )


def test_profile_link_is_explicit_and_unique(users, person):
    contributor, verifier = users
    assert not ProfileLink.objects.filter(person=person).exists()
    ProfileLink.objects.create(
        user=contributor, person=person, verified_by=verifier
    )
    assert person.account_link.user == contributor
    with pytest.raises(IntegrityError), transaction.atomic():
        ProfileLink.objects.create(
            user=verifier, person=person, verified_by=verifier
        )


def test_credit_and_editing_assignment_are_separate(users, project, person):
    contributor, verifier = users
    ProfileLink.objects.create(
        user=contributor, person=person, verified_by=verifier
    )
    project.contributors.create(person=person, role="Researcher")
    assert not project.editing_assignments.exists()

    assignment = ProjectEditingAssignment.objects.create(
        project=project, user=contributor, assigned_by=verifier
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        ProjectEditingAssignment.objects.create(
            project=project, user=contributor, assigned_by=verifier
        )
    assignment.revoked_at = timezone.now()
    assignment.save(update_fields=["revoked_at"])

    assert not project.editing_assignments.filter(
        revoked_at__isnull=True
    ).exists()
    assert project.contributors.get().person == person


def test_bootstrap_admin_shows_catalog_to_operator(admin_client, project):
    response = admin_client.get(reverse("admin:catalog_project_changelist"))
    assert response.status_code == 200
    assert project.title.encode() in response.content


def test_staff_editor_without_superuser_cannot_use_bootstrap_admin(
    client, project, users
):
    contributor, _ = users
    contributor.is_staff = True
    contributor.save(update_fields=["is_staff"])
    EditorialGrant.objects.create(
        user=contributor,
        role=EditorialRole.objects.create(key="writer", edit=True),
        scope="record",
        record=project,
    )
    client.force_login(contributor)
    response = client.get(reverse("admin:catalog_project_changelist"))
    assert response.status_code == 302
    assert response.url.startswith(reverse("admin:login"))
