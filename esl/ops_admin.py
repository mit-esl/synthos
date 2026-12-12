from django.contrib.admin import AdminSite
from django.contrib.admin.apps import AdminConfig
from django.utils.translation import gettext_lazy as _


class OperationsAdminSite(AdminSite):
    site_header = _("ESL backend operations")
    site_title = _("ESL backend")

    def has_permission(self, request):
        return super().has_permission(request) and bool(
            getattr(request.user, "is_superuser", False)
        )


class OperationsAdminConfig(AdminConfig):
    default_site = "esl.ops_admin.OperationsAdminSite"
