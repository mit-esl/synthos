from .base import *
from .database import postgres_database

SECRET_KEY = "test-only-key"
WHITENOISE_AUTOREFRESH = True
DATABASES = {"default": postgres_database("TEST_DATABASE_URL")}
