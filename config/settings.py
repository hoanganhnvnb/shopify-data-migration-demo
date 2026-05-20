"""Django settings for the Shopify data migration tool.

Configuration is loaded from environment variables (see ``.env.example``).
"""

from __future__ import annotations

from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DJANGO_DEBUG=(bool, False),
    DRY_RUN=(bool, True),
)
environ.Env.read_env(BASE_DIR / ".env")

# Core Django
SECRET_KEY = env("DJANGO_SECRET_KEY", default="dev-only-insecure-key")
DEBUG = env("DJANGO_DEBUG")
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Project apps
    "apps.stores",
    "apps.migrations_core",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": env.db(default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}"),
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Project-specific paths -------------------------------------------------
DATA_DIR = BASE_DIR / "data"
DATA_INPUT_DIR = DATA_DIR / "input"
DATA_OUTPUT_DIR = DATA_DIR / "output"
DATA_LOGS_DIR = DATA_DIR / "logs"
for _path in (DATA_INPUT_DIR, DATA_OUTPUT_DIR, DATA_LOGS_DIR):
    _path.mkdir(parents=True, exist_ok=True)

# --- Shopify --------------------------------------------------------------
SHOPIFY_STORE_DOMAIN = env("SHOPIFY_STORE_DOMAIN", default="")
SHOPIFY_ADMIN_ACCESS_TOKEN = env("SHOPIFY_ADMIN_ACCESS_TOKEN", default="")
SHOPIFY_API_VERSION = env("SHOPIFY_API_VERSION", default="2026-01")

# --- Source ---------------------------------------------------------------
SOURCE_TYPE = env("SOURCE_TYPE", default="csv")
SOURCE_PRODUCTS_FILE = env("SOURCE_PRODUCTS_FILE", default="data/input/products.csv")
SOURCE_VARIANTS_FILE = env("SOURCE_VARIANTS_FILE", default="data/input/variants.csv")
SOURCE_IMAGES_FILE = env("SOURCE_IMAGES_FILE", default="data/input/images.csv")
SOURCE_CATEGORIES_FILE = env("SOURCE_CATEGORIES_FILE", default="data/input/categories.csv")
SOURCE_METAFIELDS_FILE = env("SOURCE_METAFIELDS_FILE", default="data/input/metafields.csv")

# --- Logging --------------------------------------------------------------
LOG_LEVEL = env("LOG_LEVEL", default="INFO")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "[{asctime}] {levelname} {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": str(DATA_LOGS_DIR / "migration.log"),
            "maxBytes": 5 * 1024 * 1024,
            "backupCount": 5,
            "formatter": "verbose",
        },
    },
    "loggers": {
        "apps": {
            "handlers": ["console", "file"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "django": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
    },
}
