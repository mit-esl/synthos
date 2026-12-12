from django.contrib import admin

from ..models import (
    Person,
    Project,
    Publication,
    ResearchArea,
    ResearchGroup,
    Site,
)
from .person import PersonAdmin
from .project import ProjectAdmin
from .publication import PublicationAdmin
from .research_area import ResearchAreaAdmin
from .research_group import ResearchGroupAdmin
from .site import SiteAdmin

admin.site.register(Person, PersonAdmin)
admin.site.register(Project, ProjectAdmin)
admin.site.register(Publication, PublicationAdmin)
admin.site.register(ResearchArea, ResearchAreaAdmin)
admin.site.register(ResearchGroup, ResearchGroupAdmin)
admin.site.register(Site, SiteAdmin)
