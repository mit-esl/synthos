import os

from .base import *
from .database import postgres_database

DEBUG = True
WHITENOISE_USE_FINDERS = True
SECRET_KEY = "unsafe-local-development-key"
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
if local_vhost := os.environ.get("VIRTUAL_HOST"):
    ALLOWED_HOSTS.append(local_vhost)
    CSRF_TRUSTED_ORIGINS = [f"https://{local_vhost}"]
DATABASES = {"default": postgres_database("DATABASE_URL")}
