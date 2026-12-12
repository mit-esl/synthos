from django.db import IntegrityError, transaction

import pytest

from .models import ExternalIdentity


@pytest.mark.django_db
def test_external_identity_uses_issuer_and_subject_not_email(
    django_user_model,
):
    one = django_user_model.objects.create_user(
        username="one", email="shared@example.org"
    )
    two = django_user_model.objects.create_user(
        username="two", email="shared@example.org"
    )
    issuer = "https://issuer.example.org/application/o/cms/"
    ExternalIdentity.objects.create(
        user=one, issuer=issuer, subject="stable-id"
    )
    ExternalIdentity.objects.create(
        user=two, issuer="https://other.example.org", subject="stable-id"
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        ExternalIdentity.objects.create(
            user=two, issuer=issuer, subject="stable-id"
        )
    assert (
        ExternalIdentity.objects.get(issuer=issuer, subject="stable-id").user
        == one
    )
