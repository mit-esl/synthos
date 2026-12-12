from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _

from synthos.resource_ids import ResourceIDField


class User(AbstractUser):
    id = ResourceIDField(_("identifier"), prefix="user")

    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        verbose_name = _("user")
        verbose_name_plural = _("users")


class ExternalIdentity(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("user"),
        related_name="external_identities",
        on_delete=models.CASCADE,
    )
    issuer = models.URLField(_("issuer"), max_length=500)
    subject = models.CharField(_("subject"), max_length=255)
    linked_at = models.DateTimeField(_("linked at"), auto_now_add=True)

    class Meta:
        verbose_name = _("external identity")
        verbose_name_plural = _("external identities")
        constraints = [
            models.UniqueConstraint(
                fields=["issuer", "subject"], name="accounts_identity_unique"
            ),
        ]

    def __str__(self):
        return f"{self.issuer} · {self.subject}"
