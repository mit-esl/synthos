from adminutils import ModelAdmin


class SiteAdmin(ModelAdmin):
    list_display = ["name", "key", "base_url"]
    search_fields = ["name", "key"]
