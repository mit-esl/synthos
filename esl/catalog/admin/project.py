from django.contrib import admin

from adminutils import ModelAdmin

from ..models import ProjectContributor


class ProjectContributorInline(admin.TabularInline):
    model = ProjectContributor
    extra = 0
    autocomplete_fields = ["person"]


class ProjectAdmin(ModelAdmin):
    list_display = ["title", "status", "owning_group"]
    list_select_related = ["owning_group"]
    search_fields = ["title", "slug"]
    list_filter = ["status"]
    autocomplete_fields = ["owning_group", "groups", "areas"]
    inlines = [ProjectContributorInline]
