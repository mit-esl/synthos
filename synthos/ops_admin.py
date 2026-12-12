from django.contrib.admin import AdminSite
from django.contrib.admin.apps import AdminConfig
from django.utils.translation import gettext_lazy as _


class OperationsAdminSite(AdminSite):
    site_header = _("Synthos operations")
    site_title = _("Synthos")

    def has_permission(self, request):
        return super().has_permission(request) and bool(
            getattr(request.user, "is_superuser", False)
        )


class OperationsAdminConfig(AdminConfig):
    default_site = "synthos.ops_admin.OperationsAdminSite"
