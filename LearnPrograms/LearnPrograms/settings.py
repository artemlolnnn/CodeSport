"""
Django settings for LearnPrograms project.

Все секреты и режим работы берутся из переменных окружения, а не из кода.
Для локального запуска значения лежат в LearnPrograms/.env (файл в .gitignore);
пример со всеми переменными — LearnPrograms/.env.example.
"""

import os
import secrets
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(path):
    """Минимальный загрузчик .env, без внешних зависимостей.

    Уже заданные переменные окружения имеют приоритет над файлом.
    """
    if not path.exists():
        return
    for raw_line in path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, _, value = line.partition('=')
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


_load_dotenv(BASE_DIR / '.env')


def env(name, default=None):
    value = os.environ.get(name)
    return default if value is None or value == '' else value


def env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in ('1', 'true', 'yes', 'on')


def env_int(name, default):
    try:
        return int(env(name, str(default)))
    except (TypeError, ValueError):
        return int(default)


def env_list(name, default=''):
    return [item.strip() for item in env(name, default).split(',') if item.strip()]


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = env_bool('DJANGO_DEBUG', False)

SECRET_KEY = env('DJANGO_SECRET_KEY')
if not SECRET_KEY:
    if DEBUG:
        # Одноразовый ключ только для локальной отладки: сессии сбросятся
        # при перезапуске процесса. Для постоянной работы задайте ключ в .env.
        SECRET_KEY = 'dev-insecure-' + secrets.token_hex(32)
    else:
        raise ImproperlyConfigured(
            'DJANGO_SECRET_KEY не задан. Добавьте его в LearnPrograms/.env '
            'или в переменные окружения процесса.'
        )

ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1,[::1]')
CSRF_TRUSTED_ORIGINS = env_list('DJANGO_CSRF_TRUSTED_ORIGINS')

# Адреса прокси, которым разрешено сообщать клиентский IP через
# X-Forwarded-For. Пусто — заголовку не доверяем (обычный случай без прокси).
TRUSTED_PROXY_IPS = env_list('DJANGO_TRUSTED_PROXY_IPS')


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'LearnApp'
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'LearnPrograms.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [str(BASE_DIR / 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'LearnPrograms.wsgi.application'


# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Email settings for verification
EMAIL_BACKEND = env('DJANGO_EMAIL_BACKEND',
                    'django.core.mail.backends.smtp.EmailBackend')
EMAIL_HOST = env('DJANGO_EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = env_int('DJANGO_EMAIL_PORT', 587)
EMAIL_USE_TLS = env_bool('DJANGO_EMAIL_USE_TLS', True)
EMAIL_HOST_USER = env('DJANGO_EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = env('DJANGO_EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = env('DJANGO_DEFAULT_FROM_EMAIL',
                         'CodeSport <no-reply@localhost>')

SESSION_ENGINE = 'django.contrib.sessions.backends.db'
SESSION_COOKIE_AGE = 3600
SESSION_SAVE_EVERY_REQUEST = True
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'

# --- Безопасность транспорта ---------------------------------------------
# По умолчанию включается только вне DEBUG. Если сайт работает по HTTP
# (например, за прокси без TLS), отключите это в .env.
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
SECURE_SSL_REDIRECT = env_bool('DJANGO_SECURE_SSL_REDIRECT', not DEBUG)
SESSION_COOKIE_SECURE = env_bool('DJANGO_SESSION_COOKIE_SECURE', not DEBUG)
CSRF_COOKIE_SECURE = env_bool('DJANGO_CSRF_COOKIE_SECURE', not DEBUG)
SECURE_HSTS_SECONDS = env_int('DJANGO_SECURE_HSTS_SECONDS',
                              0 if DEBUG else 31536000)
SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool(
    'DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS', not DEBUG)
SECURE_HSTS_PRELOAD = env_bool('DJANGO_SECURE_HSTS_PRELOAD', False)

if env_bool('DJANGO_BEHIND_PROXY', False):
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Группа, участники которой получают доступ к панели управления.
# Права больше не привязаны к имени пользователя.
CODESPORT_ADMIN_GROUP = env('CODESPORT_ADMIN_GROUP', 'CodeSport Admins')

# --- Судья (запуск пользовательского кода) --------------------------------
# Код выполняется только в Docker-контейнере без сети и с лимитами.
# Запуск без изоляции выключен: при недоступном Docker посылки не выполняются.
JUDGE_USE_DOCKER = env_bool('JUDGE_USE_DOCKER', True)
JUDGE_ALLOW_UNSANDBOXED = env_bool('JUDGE_ALLOW_UNSANDBOXED', False)
JUDGE_MAX_CODE_BYTES = env_int('JUDGE_MAX_CODE_BYTES', 65536)
JUDGE_MAX_OUTPUT_BYTES = env_int('JUDGE_MAX_OUTPUT_BYTES', 65536)
JUDGE_MAX_TEST_CASES = env_int('JUDGE_MAX_TEST_CASES', 50)
JUDGE_MAX_CASE_BYTES = env_int('JUDGE_MAX_CASE_BYTES', 262144)
JUDGE_COMPILE_TIMEOUT = env_int('JUDGE_COMPILE_TIMEOUT', 15)
JUDGE_DOCKER_IMAGES = {
    'python': env('JUDGE_IMAGE_PYTHON', 'python:3.12-slim'),
    'javascript': env('JUDGE_IMAGE_JAVASCRIPT', 'node:20-slim'),
    'cpp': env('JUDGE_IMAGE_CPP', 'gcc:13'),
    'java': env('JUDGE_IMAGE_JAVA', 'eclipse-temurin:21-jdk'),
}

# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/

STATIC_URL = 'static/'

# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
