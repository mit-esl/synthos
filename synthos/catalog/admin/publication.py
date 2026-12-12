from django.contrib import admin

from adminutils import ModelAdmin

from ..models import PublicationAuthor


class PublicationAuthorInline(admin.TabularInline):
    model = PublicationAuthor
    extra = 0
    autocomplete_fields = ["person"]


class PublicationAdmin(ModelAdmin):
    list_display = ["title", "year", "kind", "owning_group"]
    list_select_related = ["owning_group"]
    search_fields = ["title", "doi", "slug"]
    list_filter = ["kind", "year"]
    autocomplete_fields = ["owning_group", "groups", "areas", "projects"]
    inlines = [PublicationAuthorInline]
