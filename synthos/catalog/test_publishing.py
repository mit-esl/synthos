from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

import pytest

from .models import ContentRevision, SitePlacement


@pytest.fixture()
def reviewer(django_user_model):
    return django_user_model.objects.create_user(username="publisher")


def approve(record, number, reviewer):
    return ContentRevision.objects.create(
        record=record,
        number=number,
        state=ContentRevision.State.APPROVED,
        created_by=reviewer,
        reviewed_by=reviewer,
        reviewed_at=timezone.now(),
        data={"title": f"Revision {number}"},
    )


def test_drafts_do_not_change_existing_site_placements(
    project, sites, reviewer
):
    revision = approve(project, 1, reviewer)
    SitePlacement.objects.create(
        record=project, site=sites["network"], published_revision=revision
    )
    SitePlacement.objects.create(record=project, site=sites["lab"])
    draft = ContentRevision.objects.create(
        record=project,
        number=2,
        created_by=reviewer,
        data={"title": "New draft"},
    )

    placement = SitePlacement.objects.all().published().get(record=project)
    assert placement.site == sites["network"]
    assert placement.published_revision == revision
    assert placement.published_revision_id != draft.pk


def test_placement_validation_rejects_draft_and_unrelated_revision(
    project, person, sites, reviewer
):
    draft = ContentRevision.objects.create(
        record=project, number=1, created_by=reviewer
    )
    wrong_record = approve(person, 1, reviewer)
    for revision in [draft, wrong_record]:
        placement = SitePlacement(
            record=project, site=sites["network"], published_revision=revision
        )
        with pytest.raises(ValidationError) as error:
            placement.full_clean()
        assert "published_revision" in error.value.message_dict
        # Query-level defense also excludes invalid rows written without validation.
        placement.save()
        assert (
            not SitePlacement.objects.all()
            .published()
            .filter(pk=placement.pk)
            .exists()
        )
        placement.delete()


def test_approval_requires_a_review_recorded_in_database(project, reviewer):
    with pytest.raises(IntegrityError), transaction.atomic():
        ContentRevision.objects.create(
            record=project,
            number=1,
            state=ContentRevision.State.APPROVED,
            created_by=reviewer,
        )


def test_site_placement_is_unique_and_can_feature_only_published_records(
    project, sites, reviewer
):
    with pytest.raises(IntegrityError), transaction.atomic():
        SitePlacement.objects.create(
            record=project, site=sites["network"], featured_position=1
        )
    revision = approve(project, 1, reviewer)
    SitePlacement.objects.create(
        record=project, site=sites["network"], published_revision=revision
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        SitePlacement.objects.create(record=project, site=sites["network"])
