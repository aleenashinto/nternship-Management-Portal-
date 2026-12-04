"""
Isolated Django test settings for pytest-django:
- In-memory SQLite DB
- Temporary MEDIA_ROOT (never touches production/dev media)
- Django locmem email backend (mail.outbox)
- Celery eager execution (task_always_eager = True)
- Canonical Asia/Kolkata timezone
"""
import tempfile
from .settings import *  # noqa: F401, F403

DEBUG = False
SECRET_KEY = "test-only-secret-key-not-for-production"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

MEDIA_ROOT = tempfile.mkdtemp(prefix="beat_portal_test_media_")

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

TIME_ZONE = "Asia/Kolkata"
USE_TZ = True

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "beat-portal-pytest-cache",
    }
}

# Keep PBKDF2 default in production; fast hasher for unit tests (hashed passwords still verified!)
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
