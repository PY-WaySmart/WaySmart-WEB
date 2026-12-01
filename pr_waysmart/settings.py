from pathlib import Path

import dj_database_url
from decouple import Csv, config
from django.templatetags.static import static

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config("SECRET_KEY")
DEBUG = config("DEBUG", default=False, cast=bool)
ALLOWED_HOSTS = config(
    "ALLOWED_HOSTS",
    default="localhost,127.0.0.1",
    cast=Csv(),
)

INSTALLED_APPS = [
    "unfold",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "storages",  # django-storages
    "pr_waysmart",
    "users",
    "companies",
    "drivers",
    "services",
    "routes",
    "payments",
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
}

UNFOLD = {
    "SITE_TITLE": "WaySmart Admin",
    "SITE_HEADER": "WaySmart",
    "SITE_SUBHEADER": "Panel de administración",
    "STYLES": [lambda request: static("pr_waysmart/admin.css")],
    "COLORS": {
        "base": {
            "50": "240 247 250",
            "100": "220 234 240",
            "200": "176 204 219",
            "300": "85 149 173",
            "400": "7 95 146",
            "500": "5 79 124",
            "600": "4 60 107",
            "700": "3 47 98",
            "800": "3 40 75",
            "900": "3 29 50",
            "950": "2 24 40",
        },
        "primary": {
            "50": "230 246 255",
            "100": "199 234 250",
            "200": "140 189 246",
            "300": "97 154 251",
            "400": "56 116 250",
            "500": "49 108 233",
            "600": "21 87 217",
            "700": "12 63 162",
            "800": "5 47 98",
            "900": "3 37 75",
            "950": "3 29 50",
        },
    },
}

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "pr_waysmart.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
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

WSGI_APPLICATION = "pr_waysmart.wsgi.application"
ASGI_APPLICATION = "pr_waysmart.asgi.application"

# ========== BASE DE DATOS (Neon) ==========
DATABASES = {
    "default": dj_database_url.parse(
        config("DATABASE_URL"),
        conn_max_age=600,
        conn_health_checks=True,
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

LANGUAGE_CODE = "es"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "users:login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "users:login"

# ========== STORAGE (Supabase) ==========
# Los archivos (PDF e imágenes) se suben automáticamente a Supabase
STORAGES = {
    "default": {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "access_key": config("AWS_ACCESS_KEY_ID"),
            "secret_key": config("AWS_SECRET_ACCESS_KEY"),
            "bucket_name": config("AWS_STORAGE_BUCKET_NAME"),
            "endpoint_url": config("AWS_S3_ENDPOINT_URL"),
            "region_name": config("AWS_S3_REGION_NAME", default="us-east-1"),
            "default_acl": "public-read",
            "querystring_auth": False,
            "file_overwrite": False,
            "addressing_style": "path",
        },
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

# URL pública de los archivos en Supabase
MEDIA_URL = (
    f"{config('SUPABASE_URL')}/storage/v1/object/public/"
    f"{config('AWS_STORAGE_BUCKET_NAME')}/"
)
MEDIA_ROOT = ""  # ya no se usa almacenamiento local

# ========== EMAIL ==========
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", default="")
EMAIL_BACKEND = config(
    "EMAIL_BACKEND",
    default=(
        "django.core.mail.backends.smtp.EmailBackend"
        if EMAIL_HOST_PASSWORD
        else "django.core.mail.backends.console.EmailBackend"
    ),
)
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="waysmart.business@gmail.com")
EMAIL_HOST = config("EMAIL_HOST", default="smtp-relay.brevo.com")
EMAIL_PORT = config("EMAIL_PORT", default=587, cast=int)
EMAIL_HOST_USER = config("EMAIL_HOST_USER", default="c4c270001@smtp-brevo.com")
EMAIL_USE_TLS = config("EMAIL_USE_TLS", default=True, cast=bool)