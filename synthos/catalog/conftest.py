from dataclasses import dataclass

from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

import pytest

from synthos.accounts.models import User

from .models import (
    Affiliation,
    ContentRevision,
    EditorialGrant,
    EditorialRole,
    MediaAsset,
    Person,
    ProfileLink,
    Project,
    ProjectContributor,
    ProjectEditingAssignment,
    Publication,
    PublicationAuthor,
    ResearchArea,
    ResearchGroup,
    Site,
    SitePlacement,
    SourceRecord,
)


@pytest.fixture()
def lab(db):
    return ResearchGroup.objects.create(key="optics", name="Optics Lab")


@pytest.fixture()
def partner(db):
    return ResearchGroup.objects.create(key="design", name="Design Group")


@pytest.fixture()
def sites(db):
    return {
        key: Site.objects.create(key=key, name=name)
        for key, name in [("network", "Research Network"), ("lab", "Lab Site")]
    }


@pytest.fixture()
def person(lab):
    return Person.objects.create(
        slug="alex-example", display_name="Alex Example", owning_group=lab
    )


@pytest.fixture()
def project(lab):
    return Project.objects.create(
        slug="sample-project", title="Sample project", owning_group=lab
    )


@dataclass
class CrossSite:
    lab: ResearchGroup
    partner: ResearchGroup
    lab_site: Site
    network: Site
    person: Person
    project: Project
    legacy: Project
    area: ResearchArea
    paper: Publication
    draft: ContentRevision
    editor: User
    publisher: User
    curator: User
    contributor: User
    ungranted: User


def _place(record, actor, *destinations, **data):
    # Model the result of automatic approval, not a second reviewer.
    revision = ContentRevision.objects.create(
        record=record,
        number=1,
        data=data,
        state=ContentRevision.State.APPROVED,
        created_by=actor,
        reviewed_by=actor,
        reviewed_at=timezone.now(),
    )
    for site in destinations:
        SitePlacement.objects.create(
            site=site, record=record, published_revision=revision
        )


@pytest.fixture()
def cross_site(
    lab, partner, sites, person, project, admin_user, settings, tmp_path
):
    """A synthetic deployment for catalog acceptance tests, never seed data."""
    settings.MEDIA_ROOT = tmp_path
    lab_site, network = sites["lab"], sites["network"]
    person.affiliations.create(
        group=lab, category=Affiliation.Category.GRADUATE
    )
    person.affiliations.create(
        group=partner, category=Affiliation.Category.AFFILIATE
    )
    area = ResearchArea.objects.create(
        slug="light", title="Light", owning_group=lab
    )
    project.areas.add(area)
    project.groups.add(lab)
    legacy = Project.objects.create(
        slug="early-work",
        title="Early work",
        owning_group=partner,
        start_year=2016,
    )
    SourceRecord.objects.create(
        record=legacy,
        system="archive",
        identifier="p17",
        url="https://archive.example.org/projects.php?id=17",
    )
    # A lab tag does not imply lab placement, nor does credit grant editing.
    legacy.groups.add(lab, partner)
    ProjectContributor.objects.create(
        project=legacy, person=person, role="Collaborator"
    )
    paper = Publication.objects.create(
        slug="shared-report",
        title="Shared report",
        owning_group=lab,
        kind=Publication.Kind.REPORT,
        year=2025,
        pdf=MediaAsset.objects.create(
            label="Uncleared manuscript",
            kind=MediaAsset.Kind.PDF,
            file=SimpleUploadedFile(
                "draft.pdf", b"%PDF-1.4\n% test only\n%%EOF"
            ),
        ),
    )
    paper.groups.add(lab, partner)
    paper.areas.add(area)
    paper.projects.add(project)
    PublicationAuthor.objects.create(
        publication=paper, person=person, display_name="A. Example", position=1
    )
    PublicationAuthor.objects.create(
        publication=paper, display_name="External Coauthor", position=2
    )

    editor = User.objects.create_user(username="lab-editor")
    publisher = User.objects.create_user(username="project-publisher")
    curator = User.objects.create_user(username="network-curator")
    contributor = User.objects.create_user(username="contributor")
    ungranted = User.objects.create_user(username="ungranted")
    EditorialGrant.objects.create(
        user=editor,
        role=EditorialRole.objects.create(
            key="lead", edit=True, publish=True, edit_affiliations=True
        ),
        scope="group",
        group=lab,
    )
    EditorialGrant.objects.create(
        user=publisher,
        role=EditorialRole.objects.create(key="publisher", publish=True),
        scope="record",
        record=project,
    )
    EditorialGrant.objects.create(
        user=curator,
        role=EditorialRole.objects.create(key="curator", curate=True),
        scope="site",
        site=network,
    )
    draft_only = EditorialRole.objects.create(key="editor", edit=True)
    for scope in ("own_profile", "assigned_projects"):
        EditorialGrant.objects.create(
            user=contributor, role=draft_only, scope=scope
        )
    ProfileLink.objects.create(
        user=contributor, person=person, verified_by=admin_user
    )
    ProjectEditingAssignment.objects.create(
        user=contributor, project=project, assigned_by=admin_user
    )

    _place(person, editor, lab_site, network, display_name=person.display_name)
    _place(project, editor, lab_site, network, title=project.title)
    _place(
        paper, editor, lab_site, network, title=paper.title, year=paper.year
    )
    _place(area, editor, lab_site, title=area.title)
    _place(
        legacy,
        admin_user,
        network,
        title=legacy.title,
        start_year=legacy.start_year,
    )
    draft = ContentRevision.objects.create(
        record=project,
        number=2,
        created_by=contributor,
        data={"title": project.title, "summary": "Unpublished correction"},
    )
    return CrossSite(
        lab=lab,
        partner=partner,
        lab_site=lab_site,
        network=network,
        person=person,
        project=project,
        legacy=legacy,
        area=area,
        paper=paper,
        draft=draft,
        editor=editor,
        publisher=publisher,
        curator=curator,
        contributor=contributor,
        ungranted=ungranted,
    )
