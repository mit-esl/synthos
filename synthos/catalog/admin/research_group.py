from adminutils import ModelAdmin


class ResearchGroupAdmin(ModelAdmin):
    list_display = ["name", "key", "acronym"]
    search_fields = ["name", "key", "acronym"]
