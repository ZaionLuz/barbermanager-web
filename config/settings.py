"""Configurações do BarberManager Web.

Sem configurar nada, roda em modo de desenvolvimento com SQLite (arquivo db.sqlite3).
Em produção, defina as variáveis de ambiente:
  DATABASE_URL   endereço do banco (postgresql://usuario:senha@host/banco)
  SECRET_KEY     texto longo e secreto
  DEBUG          0
  ALLOWED_HOSTS  domínios do site, separados por vírgula (ex.: barbermanager.duckdns.org)
  MP_ACCESS_TOKEN, MP_WEBHOOK_SECRET, PLANO_VALOR  cobrança pelo Mercado Pago (veja agenda/cobranca.py)
  EMAIL_HOST, EMAIL_PORT, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD, EMAIL_REMETENTE  envio de e-mail (SMTP)
  CONTATO_EMAIL  e-mail de contato mostrado nos termos e na política de privacidade
  ADMIN_EMAIL    recebe um e-mail a cada erro no servidor
  SITE_DOMINIO   domínio principal; cada barbearia ganha o seu subdomínio
                 (ex.: barbermanager.duckdns.org -> barbearia-do-ze.barbermanager.duckdns.org)
"""
import os
import tempfile
import sys
from pathlib import Path

import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = os.environ.get("DEBUG", "1") == "1"
SECRET_KEY = os.environ.get("SECRET_KEY") or ("chave-so-para-desenvolvimento" if DEBUG else None)
if not SECRET_KEY:
    raise RuntimeError("Defina a variável SECRET_KEY em produção.")

ALLOWED_HOSTS = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]").split(",") if h.strip()]
if os.environ.get("RENDER_EXTERNAL_HOSTNAME"):
    ALLOWED_HOSTS.append(os.environ["RENDER_EXTERNAL_HOSTNAME"])
SITE_DOMINIO = os.environ.get("SITE_DOMINIO", "").strip().lower().strip(".")
if SITE_DOMINIO:
    ALLOWED_HOSTS += [SITE_DOMINIO, "." + SITE_DOMINIO, "127.0.0.1", "localhost"]
CSRF_TRUSTED_ORIGINS = ["https://" + h.lstrip(".") for h in ALLOWED_HOSTS if h not in ("localhost", "127.0.0.1", "[::1]")]
if SITE_DOMINIO:
    CSRF_TRUSTED_ORIGINS.append("https://*." + SITE_DOMINIO)

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "agenda",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "agenda.subdominio.SubdominioMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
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
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
]

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
# Horários guardados no horário de Brasília, sem conversão de fuso.
USE_TZ = False

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
TESTANDO = len(sys.argv) > 1 and sys.argv[1] == "test"
if TESTANDO:
    # Nos testes os arquivos estáticos não passam pelo collectstatic.
    STORAGES["staticfiles"] = {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# E-mail (recuperação de senha). Sem EMAIL_HOST, o e-mail só aparece no log do servidor.
EMAIL_HOST = os.environ.get("EMAIL_HOST", "")
if EMAIL_HOST:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
    EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
    EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
    EMAIL_USE_TLS = EMAIL_PORT == 587
    EMAIL_USE_SSL = EMAIL_PORT == 465
    EMAIL_TIMEOUT = 15
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEFAULT_FROM_EMAIL = os.environ.get("EMAIL_REMETENTE", "BarberManager <" + (EMAIL_HOST_USER if EMAIL_HOST else "nao-responda@localhost") + ">")
PASSWORD_RESET_TIMEOUT = 60 * 60 * 24

# E-mail de contato mostrado nos termos e na política de privacidade
CONTATO_EMAIL = os.environ.get("CONTATO_EMAIL", "")

LOGIN_URL = "entrar"
LOGIN_REDIRECT_URL = "painel"
LOGOUT_REDIRECT_URL = "inicio"
SESSION_COOKIE_AGE = 30 * 24 * 3600

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True


# Limite de tentativas (login, cadastro, senha e agendamento online). Cache em arquivo para valer entre os processos do Gunicorn.
LIMITE_TENTATIVAS = not TESTANDO
CACHES = {"default": {
    "BACKEND": "django.core.cache.backends.filebased.FileBasedCache",
    "LOCATION": os.environ.get("CACHE_DIR", os.path.join(tempfile.gettempdir(), "barbermanager-cache")),
}} if not TESTANDO else {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

# Erros no servidor viram e-mail para ADMIN_EMAIL (precisa do e-mail configurado).
ADMINS = [("Admin", e.strip()) for e in os.environ.get("ADMIN_EMAIL", "").split(",") if e.strip()]
SERVER_EMAIL = DEFAULT_FROM_EMAIL
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {"class": "logging.StreamHandler"},
        "mail_admins": {"class": "django.utils.log.AdminEmailHandler", "level": "ERROR",
                        "filters": ["require_debug_false"]},
    },
    "filters": {"require_debug_false": {"()": "django.utils.log.RequireDebugFalse"}},
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {
        "django.request": {"handlers": ["console", "mail_admins"], "level": "ERROR", "propagate": False},
        "agenda": {"handlers": ["console", "mail_admins"], "level": "INFO", "propagate": False},
    },
}
