from adminutils import ModelAdmin


class ResearchAreaAdmin(ModelAdmin):
    list_display = ["title", "owning_group", "position"]
    list_select_related = ["owning_group"]
    search_fields = ["title", "slug"]
    autocomplete_fields = ["owning_group"]
