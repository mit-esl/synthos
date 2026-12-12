import os

import dj_database_url

from .base import *

SECRET_KEY = "test-only-key"
WHITENOISE_AUTOREFRESH = True
DATABASES = {
    "default": dj_database_url.parse(
        os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:")
    )
}
