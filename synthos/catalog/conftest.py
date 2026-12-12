import pytest

from .models import Person, Project, ResearchGroup, Site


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
