from typing import TYPE_CHECKING
from uuid import UUID

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.utils.translation import gettext_lazy as _

from synthos.resource_ids import ResourceIDField


class ContentRecord(models.Model):
    """Canonical identity and ownership shared by the typed catalog records."""

    if TYPE_CHECKING:
        owning_group_id: UUID | None

    id = ResourceIDField(_("identifier"), prefix="entry")
    slug = models.SlugField(_("slug"), max_length=180, unique=True)
    owning_group = models.ForeignKey(
        "catalog.ResearchGroup",
        verbose_name=_("owning group"),
        related_name="owned_records",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        help_text=_(
            "Leave empty for content managed by the shared editorial team."
        ),
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        ordering = ["slug"]
        verbose_name = _("content record")
        verbose_name_plural = _("content records")

    def __str__(self):
        return self.slug


class Person(ContentRecord):
    display_name = models.CharField(_("display name"), max_length=250)
    title = models.CharField(_("title"), max_length=250, blank=True)
    bio = models.TextField(_("biography"), blank=True)
    public_email = models.EmailField(_("public email"), blank=True)
    website_url = models.URLField(_("website URL"), blank=True)

    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        ordering = ["display_name", "slug"]
        verbose_name = _("person")
        verbose_name_plural = _("people")

    def __str__(self):
        return self.display_name


class Affiliation(models.Model):
    class Category(models.TextChoices):
        FACULTY = "faculty", _("Faculty")
        RESEARCH_STAFF = "research_staff", _("Research staff")
        ADMIN_STAFF = "admin_staff", _("Administrative staff")
        GRADUATE = "graduate", _("Graduate student")
        ALUMNI = "alumni", _("Alumni")
        AFFILIATE = "affiliate", _("Affiliate")

    person = models.ForeignKey(
        Person,
        verbose_name=_("person"),
        related_name="affiliations",
        on_delete=models.CASCADE,
    )
    group = models.ForeignKey(
        "catalog.ResearchGroup",
        verbose_name=_("group"),
        related_name="affiliations",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    external_organization = models.CharField(
        _("external organization"), max_length=250, blank=True
    )
    category = models.CharField(
        _("category"), max_length=24, choices=Category.choices
    )
    title = models.CharField(_("title"), max_length=250, blank=True)
    starts_on = models.DateField(_("starts on"), null=True, blank=True)
    ends_on = models.DateField(_("ends on"), null=True, blank=True)
    position = models.PositiveIntegerField(_("position"), default=0)

    class Meta:
        ordering = ["position", "id"]
        verbose_name = _("affiliation")
        verbose_name_plural = _("affiliations")
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(group__isnull=False, external_organization="")
                    | (Q(group__isnull=True) & ~Q(external_organization=""))
                ),
                name="catalog_affiliation_one_organization",
            ),
            models.CheckConstraint(
                condition=(
                    Q(starts_on__isnull=True)
                    | Q(ends_on__isnull=True)
                    | Q(ends_on__gte=F("starts_on"))
                ),
                name="catalog_affiliation_date_order",
            ),
        ]

    def __str__(self):
        organization = self.group or self.external_organization
        return f"{self.person} · {organization}"


class ResearchArea(ContentRecord):
    title = models.CharField(_("title"), max_length=250)
    summary = models.TextField(_("summary"), blank=True)
    body = models.TextField(_("body"), blank=True)
    position = models.PositiveIntegerField(_("position"), default=0)

    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        ordering = ["position", "title", "slug"]
        verbose_name = _("research area")
        verbose_name_plural = _("research areas")

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        if self.owning_group_id is None:
            raise ValidationError(
                {
                    "owning_group": _(
                        "Research areas must have an owning group."
                    )
                }
            )


class Sponsor(models.Model):
    name = models.CharField(_("name"), max_length=250, unique=True)
    website_url = models.URLField(_("website URL"), blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("sponsor")
        verbose_name_plural = _("sponsors")

    def __str__(self):
        return self.name


class Project(ContentRecord):
    class Status(models.TextChoices):
        UNKNOWN = "unknown", _("Unknown")
        ACTIVE = "active", _("Active")
        COMPLETED = "completed", _("Completed")

    title = models.CharField(_("title"), max_length=250)
    summary = models.TextField(_("summary"), blank=True)
    body = models.TextField(_("body"), blank=True)
    status = models.CharField(
        _("status"),
        max_length=12,
        choices=Status.choices,
        default=Status.UNKNOWN,
    )
    start_year = models.PositiveSmallIntegerField(
        _("start year"),
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(9999)],
    )
    end_year = models.PositiveSmallIntegerField(
        _("end year"),
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(9999)],
    )
    started_on = models.DateField(_("started on"), null=True, blank=True)
    ended_on = models.DateField(_("ended on"), null=True, blank=True)
    website_url = models.URLField(_("website URL"), blank=True)
    groups = models.ManyToManyField(
        "catalog.ResearchGroup",
        verbose_name=_("participating groups"),
        related_name="projects",
        blank=True,
    )
    areas = models.ManyToManyField(
        ResearchArea,
        verbose_name=_("areas"),
        related_name="projects",
        blank=True,
    )
    sponsors = models.ManyToManyField(
        Sponsor,
        verbose_name=_("sponsors"),
        related_name="projects",
        blank=True,
    )
    people = models.ManyToManyField(
        Person,
        verbose_name=_("people"),
        related_name="projects",
        through="catalog.ProjectContributor",
        blank=True,
    )

    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        ordering = ["title", "slug"]
        verbose_name = _("project")
        verbose_name_plural = _("projects")
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(start_year__isnull=True)
                    | Q(end_year__isnull=True)
                    | Q(end_year__gte=F("start_year"))
                ),
                name="catalog_project_year_order",
            ),
            models.CheckConstraint(
                condition=(
                    Q(started_on__isnull=True)
                    | Q(ended_on__isnull=True)
                    | Q(ended_on__gte=F("started_on"))
                ),
                name="catalog_project_date_order",
            ),
        ]

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        start = self.started_on.year if self.started_on else self.start_year
        end = self.ended_on.year if self.ended_on else self.end_year
        errors = {}
        if self.started_on and self.start_year not in (None, start):
            errors["start_year"] = _("Must match the start date's year.")
        if self.ended_on and self.end_year not in (None, end):
            errors["end_year"] = _("Must match the end date's year.")
        if start and end and end < start:
            errors["end_year"] = _("The project cannot end before it starts.")
        if errors:
            raise ValidationError(errors)


class ProjectContributor(models.Model):
    project = models.ForeignKey(
        Project,
        verbose_name=_("project"),
        related_name="contributors",
        on_delete=models.CASCADE,
    )
    person = models.ForeignKey(
        Person,
        verbose_name=_("person"),
        related_name="project_credits",
        on_delete=models.PROTECT,
    )
    role = models.CharField(_("role"), max_length=200, blank=True)
    position = models.PositiveIntegerField(_("position"), default=0)

    class Meta:
        ordering = ["position", "id"]
        verbose_name = _("project contributor")
        verbose_name_plural = _("project contributors")
        constraints = [
            models.UniqueConstraint(
                fields=["project", "person"],
                name="catalog_project_person_unique",
            ),
        ]

    def __str__(self):
        return f"{self.project} · {self.person}"
