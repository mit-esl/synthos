from django.contrib import admin

from adminutils import ModelAdmin

from ..models import Affiliation


class PersonAffiliationInline(admin.TabularInline):
    model = Affiliation
    extra = 0
    autocomplete_fields = ["group"]


class PersonAdmin(ModelAdmin):
    list_display = ["display_name", "slug", "owning_group"]
    list_select_related = ["owning_group"]
    search_fields = ["display_name", "slug"]
    autocomplete_fields = ["owning_group"]
    inlines = [PersonAffiliationInline]
