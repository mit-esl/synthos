import pytest

from .models import Person, Project, ResearchGroup, Site


@pytest.fixture()
def serg(db):
    return ResearchGroup.objects.get(key="serg")


@pytest.fixture()
def sites(db):
    return {site.key: site for site in Site.objects.all()}


@pytest.fixture()
def person(serg):
    return Person.objects.create(
        slug="alex-example", display_name="Alex Example", owning_group=serg
    )


@pytest.fixture()
def project(serg):
    return Project.objects.create(
        slug="sample-project", title="Sample project", owning_group=serg
    )
