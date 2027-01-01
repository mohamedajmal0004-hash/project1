import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "fittrack-ai-dev-secret-change-in-production-2026")
    DATABASE = os.environ.get("FITTRACK_DB", os.path.join(BASE_DIR, "instance", "fittrack.db"))
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"
    PERMANENT_SESSION_LIFETIME = timedelta(days=14)
    WTF_CSRF_ENABLED = True
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2 MB
    AUTO_SEED_DEMO = os.environ.get("AUTO_SEED_DEMO", "1") == "1"


class TestConfig(Config):
    TESTING = True
    DATABASE = ":memory:"
    AUTO_SEED_DEMO = False
    SESSION_COOKIE_SECURE = False
