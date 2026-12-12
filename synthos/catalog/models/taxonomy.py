from pathlib import PurePosixPath
from uuid import uuid4

from django.db import models
from django.utils.translation import gettext_lazy as _

from synthos.resource_ids import ResourceIDField


class ResearchGroup(models.Model):
    id = ResourceIDField(_("identifier"), prefix="group")
    key = models.SlugField(_("key"), unique=True)
    name = models.CharField(_("name"), max_length=200)
    acronym = models.CharField(_("acronym"), max_length=24, blank=True)
    website_url = models.URLField(_("website URL"), blank=True)

    class Meta:
        ordering = ["name", "key"]
        verbose_name = _("research group")
        verbose_name_plural = _("research groups")

    def __str__(self):
        return self.name


class Site(models.Model):
    id = ResourceIDField(_("identifier"), prefix="site")
    key = models.SlugField(_("key"), unique=True)
    name = models.CharField(_("name"), max_length=200)
    base_url = models.URLField(_("base URL"), blank=True)

    class Meta:
        ordering = ["key"]
        verbose_name = _("site")
        verbose_name_plural = _("sites")

    def __str__(self):
        return self.name


def media_upload_path(instance, filename):
    suffix = PurePosixPath(filename).suffix.lower()
    return f"catalog/{instance.pk}/{uuid4().hex}{suffix}"


class MediaAsset(models.Model):
    class Kind(models.TextChoices):
        IMAGE = "image", _("Image")
        PDF = "pdf", _("PDF")

    class Visibility(models.TextChoices):
        PRIVATE = "private", _("Private")
        APPROVED = "approved", _("Approved for public use")
        WITHDRAWN = "withdrawn", _("Withdrawn")

    id = ResourceIDField(_("identifier"), prefix="asset")
    label = models.CharField(_("label"), max_length=200)
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices)
    file = models.FileField(
        _("file"), upload_to=media_upload_path, max_length=255
    )
    attribution = models.CharField(
        _("attribution"), max_length=250, blank=True
    )
    rights_note = models.TextField(_("rights note"), blank=True)
    visibility = models.CharField(
        _("visibility"),
        max_length=12,
        choices=Visibility.choices,
        default=Visibility.PRIVATE,
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)

    class Meta:
        ordering = ["label", "id"]
        verbose_name = _("media asset")
        verbose_name_plural = _("media assets")

    def __str__(self):
        return self.label
