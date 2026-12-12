import os

import dj_database_url

from .base import *

DEBUG = True
WHITENOISE_USE_FINDERS = True
SECRET_KEY = "unsafe-local-development-key"
LOCAL_VHOST = (
    os.environ.get("VIRTUAL_HOST") or "esl-backend.local.stoppani.name"
)
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]", LOCAL_VHOST]
CSRF_TRUSTED_ORIGINS = [f"https://{LOCAL_VHOST}"]
DATABASES = {
    "default": dj_database_url.parse(
        os.environ.get("DATABASE_URL", f"sqlite:///{BASE_DIR / 'db.sqlite3'}")  # noqa: F405
    )
}
