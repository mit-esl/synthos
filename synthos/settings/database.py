import os

from django.core.exceptions import ImproperlyConfigured

import dj_database_url


def postgres_database(variable: str):
    url = os.environ.get(variable)
    if not url:
        raise ImproperlyConfigured(f"Set {variable} to a PostgreSQL URL.")

    config = dj_database_url.parse(url)
    if config.get("ENGINE") != "django.db.backends.postgresql":
        raise ImproperlyConfigured(f"{variable} must be a PostgreSQL URL.")

    return config
