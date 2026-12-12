from django.core.exceptions import ValidationError
from django.core.validators import (
    MaxValueValidator,
    MinValueValidator,
    RegexValidator,
)
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower
from django.utils.translation import gettext_lazy as _

from .records import ContentRecord, Person, Project, ResearchArea
from .taxonomy import MediaAsset


class Publication(ContentRecord):
    class Kind(models.TextChoices):
        JOURNAL = "journal", _("Journal article")
        CONFERENCE = "conference", _("Conference paper")
        THESIS = "thesis", _("Thesis")
        BOOK = "book", _("Book")
        CHAPTER = "chapter", _("Book chapter")
        REPORT = "report", _("Report")
        OTHER = "other", _("Other")

    title = models.CharField(_("title"), max_length=500)
    kind = models.CharField(_("kind"), max_length=16, choices=Kind.choices)
    year = models.PositiveSmallIntegerField(
        _("year"), validators=[MinValueValidator(1), MaxValueValidator(9999)]
    )
    published_on = models.DateField(
        _("publication date"), null=True, blank=True
    )
    venue = models.CharField(_("venue"), max_length=250, blank=True)
    citation_details = models.TextField(_("citation details"), blank=True)
    abstract = models.TextField(_("abstract"), blank=True)
    doi = models.CharField(
        _("DOI"),
        max_length=255,
        blank=True,
        validators=[
            RegexValidator(
                r"\A10\.[0-9]{4,9}/\S+\Z",
                message=_("Enter a bare DOI, such as 10.1000/example."),
                code="invalid_doi",
            ),
        ],
    )
    publisher_url = models.URLField(_("publisher URL"), blank=True)
    repository_url = models.URLField(_("repository URL"), blank=True)
    pdf = models.ForeignKey(
        MediaAsset,
        verbose_name=_("PDF"),
        related_name="publications",
        on_delete=models.PROTECT,
        limit_choices_to={"kind": MediaAsset.Kind.PDF},
        null=True,
        blank=True,
    )
    groups = models.ManyToManyField(
        "catalog.ResearchGroup",
        verbose_name=_("participating groups"),
        related_name="publications",
        blank=True,
    )
    areas = models.ManyToManyField(
        ResearchArea,
        verbose_name=_("areas"),
        related_name="publications",
        blank=True,
    )
    projects = models.ManyToManyField(
        Project,
        verbose_name=_("projects"),
        related_name="publications",
        blank=True,
    )

    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        ordering = ["-year", "title", "slug"]
        verbose_name = _("publication")
        verbose_name_plural = _("publications")
        constraints = [
            models.UniqueConstraint(
                Lower("doi"), condition=~Q(doi=""), name="catalog_doi_unique"
            ),
            models.CheckConstraint(
                condition=Q(year__range=(1, 9999)),
                name="catalog_valid_pub_year",
            ),
        ]

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        if self.published_on and self.year != self.published_on.year:
            raise ValidationError(
                {"published_on": _("Must match the publication year.")}
            )


class PublicationAuthor(models.Model):
    publication = models.ForeignKey(
        Publication,
        verbose_name=_("publication"),
        related_name="authors",
        on_delete=models.CASCADE,
    )
    person = models.ForeignKey(
        Person,
        verbose_name=_("person"),
        related_name="authorships",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    display_name = models.CharField(_("citation name"), max_length=250)
    position = models.PositiveIntegerField(_("position"))

    class Meta:
        ordering = ["position"]
        verbose_name = _("publication author")
        verbose_name_plural = _("publication authors")
        constraints = [
            models.UniqueConstraint(
                fields=["publication", "position"],
                name="catalog_author_position_unique",
            ),
            models.CheckConstraint(
                condition=Q(position__gte=1),
                name="catalog_author_position_start",
            ),
        ]

    def __str__(self):
        return self.display_name
