from typing import TYPE_CHECKING
from uuid import UUID

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.utils.translation import gettext_lazy as _

from synthos.resource_ids import ResourceIDField

from .records import ContentRecord
from .taxonomy import MediaAsset, Site


class ContentRevision(models.Model):
    """Editorial payload snapshot; not a public endpoint."""

    if TYPE_CHECKING:
        record_id: UUID

    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        IN_REVIEW = "review", _("In review")
        APPROVED = "approved", _("Approved")

    id = ResourceIDField(_("identifier"), prefix="revision")
    record = models.ForeignKey(
        ContentRecord,
        verbose_name=_("record"),
        related_name="revisions",
        on_delete=models.PROTECT,
    )
    number = models.PositiveIntegerField(_("revision number"))
    state = models.CharField(
        _("state"), max_length=12, choices=State.choices, default=State.DRAFT
    )
    data = models.JSONField(_("snapshot"), default=dict, blank=True)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("author"),
        related_name="content_revisions",
        on_delete=models.PROTECT,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("reviewer"),
        related_name="reviewed_revisions",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    reviewed_at = models.DateTimeField(_("reviewed at"), null=True, blank=True)

    class Meta:
        ordering = ["-number"]
        verbose_name = _("content revision")
        verbose_name_plural = _("content revisions")
        constraints = [
            models.UniqueConstraint(
                fields=["record", "number"], name="catalog_revision_unique"
            ),
            models.CheckConstraint(
                condition=Q(number__gte=1),
                name="catalog_revision_number_start",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        state="approved",
                        reviewed_by__isnull=False,
                        reviewed_at__isnull=False,
                    )
                    | (
                        Q(state__in=["draft", "review"])
                        & Q(reviewed_by__isnull=True, reviewed_at__isnull=True)
                    )
                ),
                name="catalog_revision_review_metadata",
            ),
        ]

    def __str__(self):
        return f"{self.record} · r{self.number}"

    def clean(self):
        super().clean()
        if not isinstance(self.data, dict):
            raise ValidationError({"data": _("Expected a record object.")})


class SitePlacementQuerySet(models.QuerySet["SitePlacement"]):
    def published(self):
        return self.filter(
            published_revision__state=ContentRevision.State.APPROVED,
            published_revision__record_id=F("record_id"),
        )


class SitePlacement(models.Model):
    if TYPE_CHECKING:
        record_id: UUID
        published_revision_id: UUID | None

    site = models.ForeignKey(
        Site,
        verbose_name=_("site"),
        related_name="placements",
        on_delete=models.PROTECT,
    )
    record = models.ForeignKey(
        ContentRecord,
        verbose_name=_("record"),
        related_name="placements",
        on_delete=models.PROTECT,
    )
    published_revision = models.ForeignKey(
        ContentRevision,
        verbose_name=_("published revision"),
        related_name="placements",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    featured_position = models.PositiveIntegerField(
        _("featured position"), null=True, blank=True
    )

    objects = SitePlacementQuerySet.as_manager()

    class Meta:
        verbose_name = _("site placement")
        verbose_name_plural = _("site placements")
        constraints = [
            models.UniqueConstraint(
                fields=["site", "record"], name="catalog_placement_unique"
            ),
            models.CheckConstraint(
                condition=(
                    Q(featured_position__isnull=True)
                    | Q(published_revision__isnull=False)
                ),
                name="catalog_published_before_feature",
            ),
        ]

    def __str__(self):
        return f"{self.site} · {self.record}"

    def clean(self):
        super().clean()
        if self.published_revision_id is None:
            return
        try:
            revision = self.published_revision
        except ContentRevision.DoesNotExist:
            return  # The foreign key validator reports missing revisions.
        if revision and (
            revision.record_id != self.record_id
            or revision.state != ContentRevision.State.APPROVED
        ):
            raise ValidationError(
                {
                    "published_revision": _(
                        "Select an approved revision of this same record."
                    ),
                }
            )


class ContentImage(models.Model):
    record = models.OneToOneField(
        ContentRecord,
        verbose_name=_("record"),
        related_name="image",
        on_delete=models.CASCADE,
    )
    asset = models.ForeignKey(
        MediaAsset,
        verbose_name=_("image"),
        related_name="image_uses",
        on_delete=models.PROTECT,
        limit_choices_to={"kind": MediaAsset.Kind.IMAGE},
    )
    alt_text = models.CharField(_("alt text"), max_length=300, blank=True)
    is_decorative = models.BooleanField(_("decorative image"), default=False)

    class Meta:
        verbose_name = _("content image")
        verbose_name_plural = _("content images")
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(is_decorative=True, alt_text="")
                    | (Q(is_decorative=False) & ~Q(alt_text=""))
                ),
                name="catalog_image_has_accessible_label",
            ),
        ]

    def __str__(self):
        return f"{self.record} · {self.asset}"


class SourceRecord(models.Model):
    record = models.ForeignKey(
        ContentRecord,
        verbose_name=_("record"),
        related_name="sources",
        on_delete=models.PROTECT,
    )
    system = models.CharField(_("source system"), max_length=100)
    identifier = models.CharField(_("source identifier"), max_length=250)
    url = models.URLField(_("source URL"), max_length=1000, blank=True)
    captured_at = models.DateTimeField(_("captured at"), null=True, blank=True)
    imported_at = models.DateTimeField(_("imported at"), auto_now_add=True)

    class Meta:
        verbose_name = _("source record")
        verbose_name_plural = _("source records")
        constraints = [
            models.UniqueConstraint(
                fields=["system", "identifier"], name="catalog_source_unique"
            ),
        ]

    def __str__(self):
        return f"{self.system} · {self.identifier}"
