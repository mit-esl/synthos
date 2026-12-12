import os

from .base import *
from .database import postgres_database

DEBUG = True
WHITENOISE_USE_FINDERS = True
SECRET_KEY = "unsafe-local-development-key"
LOCAL_VHOST = os.environ.get("VIRTUAL_HOST") or "synthos.local.stoppani.name"
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]", LOCAL_VHOST]
CSRF_TRUSTED_ORIGINS = [f"https://{LOCAL_VHOST}"]
DATABASES = {"default": postgres_database("DATABASE_URL")}
