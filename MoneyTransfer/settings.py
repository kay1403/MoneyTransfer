from pathlib import Path
import sys
import dj_database_url
import urllib.parse
import environ
from datetime import timedelta

# ------------------------
# Chemins de base avec pathlib (plus moderne)
# ------------------------
BASE_DIR = Path(__file__).resolve().parent.parent

# ------------------------
# Environnement et validation
# ------------------------
env = environ.Env(
    DEBUG=(bool, False),
    SECURE_SSL_REDIRECT=(bool, True),
    SESSION_COOKIE_SECURE=(bool, True),
    CSRF_COOKIE_SECURE=(bool, True),
)

# Charger le fichier .env s'il existe
env_file = BASE_DIR / '.env'
if env_file.exists():
    environ.Env.read_env(env_file)

# Vérification des variables critiques
REQUIRED_ENV_VARS = ['SECRET_KEY', 'DATABASE_URL']
missing_vars = [var for var in REQUIRED_ENV_VARS if not env(var, default=None)]
if missing_vars:
    raise Exception(f"❌ Variables d'environnement manquantes: {', '.join(missing_vars)}")

# ------------------------
# Sécurité et debug
# ------------------------
SECRET_KEY = env('SECRET_KEY')
DEBUG = env('DEBUG')

ALLOWED_HOSTS = [
    "moneytransfer-db23.onrender.com",
    "moneytransfer.onrender.com",
    "127.0.0.1",
    "localhost"
]

if DEBUG:
    ALLOWED_HOSTS.extend(['*'])  # Plus permissif en dev

# ------------------------
# Applications installées
# ------------------------
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'channels',
    'core',
    'accounts',
    'transactions',
]

AUTH_USER_MODEL = 'accounts.User'
ASGI_APPLICATION = "MoneyTransfer.asgi.application"

# ------------------------
# Redis / Channels
# ------------------------
redis_url = env('REDIS_URL', default='redis://127.0.0.1:6379')
parsed_redis = urllib.parse.urlparse(redis_url)

# Construction de l'URL Redis complète pour channels_redis
if parsed_redis.password:
    redis_auth = f":{parsed_redis.password}@"
else:
    redis_auth = ""

redis_full_url = f"{parsed_redis.scheme}://{redis_auth}{parsed_redis.hostname}:{parsed_redis.port}{parsed_redis.path}"

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [redis_full_url],
            "ssl": parsed_redis.scheme == "rediss",
        },
    },
}

# ------------------------
# REST Framework
# ------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_RENDERER_CLASSES": (
        "rest_framework.renderers.JSONRenderer",
    ),
    "DEFAULT_PARSER_CLASSES": (
        "rest_framework.parsers.JSONParser",
    ),
}

if DEBUG:
    REST_FRAMEWORK["DEFAULT_RENDERER_CLASSES"] = (
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",  # Interface web en dev
    )

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=1),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}

# ------------------------
# Middleware
# ------------------------
MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# ------------------------
# CORS Configuration
# ------------------------
CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:3000",
    "https://moneytransfergr.netlify.app",
]

CORS_ALLOW_CREDENTIALS = True

CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
]

CSRF_TRUSTED_ORIGINS = [
    "https://moneytransfergr.netlify.app",
    "http://localhost:5173",
    "http://localhost:3000",
]

# ------------------------
# HTTPS & sécurité cookies (conditionnel)
# ------------------------
SECURE_SSL_REDIRECT = env('SECURE_SSL_REDIRECT') if not DEBUG else False
SESSION_COOKIE_SECURE = env('SESSION_COOKIE_SECURE') if not DEBUG else False
CSRF_COOKIE_SECURE = env('CSRF_COOKIE_SECURE') if not DEBUG else False
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_HSTS_PRELOAD = not DEBUG
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')  # Important pour Render

# ------------------------
# URLs et Templates
# ------------------------
ROOT_URLCONF = 'MoneyTransfer.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'] if (BASE_DIR / 'templates').exists() else [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.template.context_processors.static',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'MoneyTransfer.wsgi.application'

# ------------------------
# Database PostgreSQL
# ------------------------
DATABASES = {
    'default': dj_database_url.parse(
        env('DATABASE_URL'),
        conn_max_age=600,
        ssl_require=True  # Forcer SSL pour la prod
    )
}

# ------------------------
# Validation des mots de passe
# ------------------------
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ------------------------
# Internationalisation
# ------------------------
LANGUAGE_CODE = 'fr-fr'  # Pourquoi pas français si l'application est en français ?
TIME_ZONE = 'Europe/Paris'
USE_I18N = True
USE_TZ = True

# ------------------------
# Static & Media files
# ------------------------
STATIC_URL = '/static/'
STATICFILES_DIRS = []

# Ajout du dossier frontend seulement s'il existe
frontend_dist = BASE_DIR / 'money-transfer-frontend' / 'dist'
if frontend_dist.exists():
    STATICFILES_DIRS.append(frontend_dist)

STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# ------------------------
# Configuration des logs robuste
# ------------------------
# Essayer de créer un dossier logs, sinon utiliser /tmp
LOG_DIR = BASE_DIR / 'logs'
try:
    LOG_DIR.mkdir(exist_ok=True)
    LOG_FILE = LOG_DIR / 'django.log'
except (PermissionError, OSError):
    # Fallback vers /tmp en lecture seule (comme sur Render)
    LOG_DIR = Path('/tmp')
    LOG_FILE = LOG_DIR / 'django.log'

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {asctime} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': str(LOG_FILE),
            'formatter': 'verbose',
        },
        'console': {
            'level': 'INFO',
            'class': 'logging.StreamHandler',
            'stream': sys.stdout,  # stdout au lieu de stderr
            'formatter': 'simple',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file', 'console'],
            'level': 'DEBUG' if DEBUG else 'INFO',
            'propagate': True,
        },
        'django.request': {
            'handlers': ['console'],
            'level': 'ERROR',
            'propagate': False,
        },
    },
}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ------------------------
# Informations de debug
# ------------------------
if DEBUG:
    print(f"✅ Mode DEBUG activé")
    print(f"📁 BASE_DIR: {BASE_DIR}")
    print(f"🗄️  Database: {DATABASES['default']['NAME']}")
    print(f"🔴 Redis: {redis_url}")
    print(f"📝 Logs: {LOG_FILE}")
