from datetime import date
from uuid import UUID

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

import pytest

from synthos.resource_ids import decode_resource_id, encode_resource_id

from .models import (
    Affiliation,
    ContentImage,
    ContentRecord,
    MediaAsset,
    Project,
    Publication,
    PublicationAuthor,
    ResearchArea,
    Site,
    SourceRecord,
)


def test_sites_and_groups_can_share_a_key(lab):
    site = Site.objects.create(key=lab.key, name="Partner portal")
    assert site.key == lab.key
    assert site.name != lab.name


def test_a_person_has_one_identity_across_affiliations(person, lab, partner):
    person.affiliations.create(
        group=lab, category=Affiliation.Category.FACULTY
    )
    person.affiliations.create(
        group=partner, category=Affiliation.Category.AFFILIATE
    )
    person.affiliations.create(
        external_organization="Other institution",
        category=Affiliation.Category.AFFILIATE,
    )

    assert person.affiliations.count() == 3
    assert person.owning_group == lab
    assert ContentRecord.objects.filter(pk=person.pk, person=person).exists()
    assert isinstance(person.pk, UUID)
    assert (
        decode_resource_id(
            encode_resource_id(person.pk, prefix="entry"), prefix="entry"
        )
        == person.pk
    )


@pytest.mark.parametrize(
    ("start", "end"),
    [(date(2025, 5, 1), date(2024, 5, 1)), (None, date(2024, 5, 1))],
)
def test_affiliations_validate_dates_and_organization(person, lab, start, end):
    if start is None:
        affiliation = Affiliation(
            person=person,
            group=lab,
            external_organization="Must not be a second organization",
            category=Affiliation.Category.AFFILIATE,
        )
    else:
        affiliation = Affiliation(
            person=person,
            group=lab,
            category=Affiliation.Category.AFFILIATE,
            starts_on=start,
            ends_on=end,
        )
    with pytest.raises(IntegrityError), transaction.atomic():
        affiliation.save()


def test_list_only_project_has_no_assumed_dates_or_status(project):
    assert project.status == Project.Status.UNKNOWN
    assert project.start_year is None
    assert project.summary == ""


def test_project_date_and_year_must_agree(project):
    project.started_on = date(2020, 2, 1)
    project.start_year = 2021
    with pytest.raises(ValidationError) as error:
        project.full_clean()
    assert "start_year" in error.value.message_dict


def test_project_and_publication_link_to_a_shared_research_area(
    project, lab, partner
):
    area = ResearchArea.objects.create(
        slug="research-area", title="Research area", owning_group=lab
    )
    publication = Publication.objects.create(
        slug="shared-publication",
        title="Shared publication",
        kind=Publication.Kind.REPORT,
        year=2025,
        owning_group=lab,
    )
    project.areas.add(area)
    publication.areas.add(area)
    publication.projects.add(project)
    publication.groups.add(lab, partner)

    assert Project.objects.get(areas=area) == project
    assert project.publications.get() == publication
    assert set(publication.groups.all()) == {lab, partner}


def test_citation_order_and_names_survive_profile_changes(person):
    publication = Publication.objects.create(
        slug="test-publication",
        title="Test publication",
        year=2026,
        kind=Publication.Kind.THESIS,
    )
    PublicationAuthor.objects.create(
        publication=publication,
        person=person,
        display_name="A. Example",
        position=2,
    )
    PublicationAuthor.objects.create(
        publication=publication, display_name="External Coauthor", position=1
    )
    person.display_name = "New name"
    person.save()

    authors = PublicationAuthor.objects.filter(publication=publication)
    assert list(authors.values_list("display_name", flat=True)) == [
        "External Coauthor",
        "A. Example",
    ]
    with pytest.raises(IntegrityError), transaction.atomic():
        PublicationAuthor.objects.create(
            publication=publication,
            display_name="Duplicate position",
            position=1,
        )


def test_dois_are_unique_without_requiring_every_publication_to_have_one(db):
    def create(slug, doi=""):
        return Publication.objects.create(
            slug=slug,
            title=slug,
            kind=Publication.Kind.REPORT,
            year=2025,
            doi=doi,
        )

    create("with-doi", "10.1000/Example")
    create("no-doi-one")
    create("no-doi-two")
    with pytest.raises(IntegrityError), transaction.atomic():
        create("duplicate-doi", "10.1000/example")
    assert Publication.objects.count() == 3


def test_legacy_identifiers_are_namespaced(person):
    SourceRecord.objects.create(
        record=person, system="wordpress", identifier="37"
    )
    SourceRecord.objects.create(
        record=person, system="legacy", identifier="37"
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        SourceRecord.objects.create(
            record=person, system="wordpress", identifier="37"
        )
    assert person.sources.count() == 2


def test_images_default_to_private_and_require_an_accessibility_choice(person):
    image = MediaAsset.objects.create(
        label="Example image", kind=MediaAsset.Kind.IMAGE, file="example.jpg"
    )
    assert image.visibility == MediaAsset.Visibility.PRIVATE
    with pytest.raises(IntegrityError), transaction.atomic():
        ContentImage.objects.create(record=person, asset=image)
    assert (
        ContentImage.objects.create(
            record=person, asset=image, alt_text="Example photo"
        ).alt_text
        == "Example photo"
    )
