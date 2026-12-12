from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from .records import ContentRecord, Person, Project
from .taxonomy import ResearchGroup, Site


class ProfileLink(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        verbose_name=_("user"),
        related_name="profile_link",
        on_delete=models.CASCADE,
    )
    person = models.OneToOneField(
        Person,
        verbose_name=_("person"),
        related_name="account_link",
        on_delete=models.PROTECT,
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("verified by"),
        related_name="verified_profile_links",
        on_delete=models.PROTECT,
    )
    verified_at = models.DateTimeField(_("verified at"), auto_now_add=True)

    class Meta:
        verbose_name = _("verified profile link")
        verbose_name_plural = _("verified profile links")

    def __str__(self):
        return f"{self.user} · {self.person}"


class ProjectEditingAssignment(models.Model):
    """Access to edit is independent of a public contributor credit."""

    project = models.ForeignKey(
        Project,
        verbose_name=_("project"),
        related_name="editing_assignments",
        on_delete=models.CASCADE,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("user"),
        related_name="project_editing_assignments",
        on_delete=models.CASCADE,
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("assigned by"),
        related_name="granted_project_editing_assignments",
        on_delete=models.PROTECT,
    )
    assigned_at = models.DateTimeField(_("assigned at"), auto_now_add=True)
    revoked_at = models.DateTimeField(_("revoked at"), null=True, blank=True)

    class Meta:
        verbose_name = _("project editing assignment")
        verbose_name_plural = _("project editing assignments")
        constraints = [
            models.UniqueConstraint(
                fields=["project", "user"],
                condition=Q(revoked_at__isnull=True),
                name="catalog_active_project_editor_unique",
            ),
        ]

    def __str__(self):
        return f"{self.project} · {self.user}"


class EditorialGrant(models.Model):
    class Role(models.TextChoices):
        EDITOR = "editor", _("Editor")
        PUBLISHER = "publisher", _("Publisher")
        CURATOR = "curator", _("Site curator")

    class Scope(models.TextChoices):
        GROUP = "group", _("Group")
        RECORD = "record", _("Named record")
        SITE = "site", _("Site")
        UMBRELLA = "umbrella", _("Shared editorial team")
        OWN_PROFILE = "own_profile", _("Own profile")
        ASSIGNED_PROJECTS = "assigned_projects", _("Assigned projects")

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("user"),
        related_name="editorial_grants",
        on_delete=models.CASCADE,
    )
    role = models.CharField(_("role"), max_length=12, choices=Role.choices)
    scope = models.CharField(_("scope"), max_length=24, choices=Scope.choices)
    group = models.ForeignKey(
        ResearchGroup,
        verbose_name=_("group"),
        related_name="editorial_grants",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    record = models.ForeignKey(
        ContentRecord,
        verbose_name=_("record"),
        related_name="editorial_grants",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    site = models.ForeignKey(
        Site,
        verbose_name=_("site"),
        related_name="editorial_grants",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    granted_at = models.DateTimeField(_("granted at"), auto_now_add=True)

    class Meta:
        verbose_name = _("editorial grant")
        verbose_name_plural = _("editorial grants")
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(
                        role__in=["editor", "publisher"],
                        scope="group",
                        group__isnull=False,
                        record__isnull=True,
                        site__isnull=True,
                    )
                    | Q(
                        role__in=["editor", "publisher"],
                        scope="record",
                        record__isnull=False,
                        group__isnull=True,
                        site__isnull=True,
                    )
                    | Q(
                        role="curator",
                        scope="site",
                        site__isnull=False,
                        group__isnull=True,
                        record__isnull=True,
                    )
                    | (
                        Q(
                            group__isnull=True,
                            record__isnull=True,
                            site__isnull=True,
                        )
                        & (
                            Q(
                                role__in=["editor", "publisher"],
                                scope="umbrella",
                            )
                            | Q(
                                role="editor",
                                scope__in=["own_profile", "assigned_projects"],
                            )
                        )
                    )
                ),
                name="catalog_grant_valid_role_scope",
            ),
            *[
                models.UniqueConstraint(
                    fields=["user", "role", "scope", target],
                    condition=Q(**{f"{target}__isnull": False}),
                    name=f"catalog_grant_{target}_unique",
                )
                for target in ["group", "record", "site"]
            ],
            models.UniqueConstraint(
                fields=["user", "role", "scope"],
                condition=Q(
                    group__isnull=True, record__isnull=True, site__isnull=True
                ),
                name="catalog_grant_unbound_unique",
            ),
        ]

    def __str__(self):
        return f"{self.user} · {self.role} · {self.scope}"
