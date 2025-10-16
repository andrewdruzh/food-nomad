from .settings_base import  *
import os

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = env("DJANGO_SECRET_KEY", default='g^3%)36=54suhbl$^c=tn9t%z^im%n-l%^8i!d4zp40%hsggj3')
ENCRYPT_KEY = env("ENCRYPT_KEY", default='g^3%)36=54suhbl$^c=tn9t%z^im%n-l%^8i!d4zp40%hsggj3')

ALLOWED_HOSTS += env("DJANGO_ALLOWED_HOSTS").split(" ")
ADMINS += [tuple(s.split(":")) for s in env("ADMINS").split(",")]
MANAGERS += [tuple(s.split(":")) for s in env("MANAGERS").split(",")]

# add apps and middleware, which should be tested
INSTALLED_APPS += [
]

MIDDLEWARE += []

TEMPLATES[0]["OPTIONS"]["context_processors"] += [
    'main.context_processor.ui_mode',
]

"""
i18n / Translations / Internationalization / Locale
"""
LANGUAGES += [
    #('ko-kr', _('Korean')),
    #('hu-hu', _('Hungarian')),
    #('es-es', _('Spanish')),
]

"""
REDIS Settings
"""
CACHES['default']['LOCATION'] = [f'redis://:{REDIS_PW}@{REDIS_HOST}:{REDIS_PORT}/0']
CACHES['message_tracking']['LOCATION'] = [f'redis://:{REDIS_PW}@{REDIS_HOST}:{REDIS_PORT}/1']

"""
STATIC Files Settings
"""
STATIC_URL = '/static/'
MEDIA_URL = '/media/'

# For Debug Toolbar
INTERNAL_IPS = [
    "127.0.0.1",
]

def show_toolbar(request):
    if DEBUG:
        return True
    else:
        return False


DEBUG_TOOLBAR_CONFIG = {
    "SHOW_TOOLBAR_CALLBACK": show_toolbar,
}

"""
django-defender settings // protection vs. brute force login attempts
"""
# Defender settings for reverse proxy
#DEFENDER_BEHIND_REVERSE_PROXY = True  # Set to True if you're behind a reverse proxy
#DEFENDER_REVERSE_PROXY_HEADER = 'HTTP_X_FORWARDED_FOR'  # Default header used by most proxies

DEFENDER_REDIS_URL = f"redis://:{REDIS_PW}@{REDIS_HOST}:{REDIS_PORT}/0"
DEFENDER_LOGIN_FAILURE_LIMIT = 1000  # Default: 3

"""
ReCaptcha Settings
docs: https://cloud.google.com/recaptcha-enterprise/docs/instrument-web-pages
"""

RECAPTCHA_SITE_KEY = env('RECAPTCHA_SITE_KEY_TEST', default="SETTINGS_DEV")
RECAPTCHA_PROJECT_ID = env('RECAPTCHA_PROJECT_ID_TEST', default="SETTINGS_DEV")

"""
LOGGING configuration for development environment

Usage:
    - Set LOG_TO_FILE=false to disable file logging entirely
    - All logs are shown in console with DEBUG level
    - Error logs are saved to debug.log (from base config)
    - Debug logs are saved to logs/debug_dev.log (development specific)
    - Enhanced console formatter shows module:line for easier debugging

Log Levels:
    DEBUG: Detailed information, typically of interest only when diagnosing problems.
    INFO: Confirmation that things are working as expected.
    WARNING: An indication that something unexpected happened, or indicative of some problem in the near future (e.g., ‘disk space low’). The software is still working as expected.
    ERROR: Due to a more serious problem, the software has not been able to perform some function.
    CRITICAL: A very serious error, indicating that the program itself may be unable to continue running.
"""

# Development-specific logging configuration
def configure_dev_logging():
    """Configure logging for development environment with enhanced debugging."""

    # Set development log levels
    LOGGING['loggers']['']['level'] = 'DEBUG'  # Catch-all logger
    LOGGING['loggers']['django']['level'] = 'DEBUG'
    LOGGING['loggers']['django']['propagate'] = True

    # Enhanced console output for development
    LOGGING['handlers']['console_debug']['level'] = 'DEBUG'
    LOGGING['formatters']['console_dev'] = {
        'format': '{levelname} {asctime} {module}:{lineno} {message}',
        'style': '{',
        'datefmt': '%H:%M:%S'
    }
    LOGGING['handlers']['console_debug']['formatter'] = 'console_dev'

    # File logging configuration
    log_to_file = os.getenv("LOG_TO_FILE", "true").lower() not in ['false', '0', 'no']

    if log_to_file:
        # Ensure logs directory exists
        logs_dir = os.path.join(BASE_DIR, 'logs')
        os.makedirs(logs_dir, exist_ok=True)

        # Keep file logging for errors only in development
        LOGGING['handlers']['file']['level'] = 'ERROR'
        # Add development-specific file handler for debug logs
        LOGGING['handlers']['debug_file'] = {
            'level': 'DEBUG',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': os.path.join(logs_dir, 'debug_dev.log'),
            'maxBytes': 5 * 1024 * 1024,  # 5MB
            'backupCount': 3,
            'formatter': 'verbose',
        }
        # Add debug file handler to main loggers
        LOGGING['loggers']['']['handlers'].append('debug_file')
    else:
        # Remove file handlers if disabled
        LOGGING['handlers'].pop('file', None)
        LOGGING['handlers'].pop('debug_file', None)
        for logger_conf in LOGGING['loggers'].values():
            logger_conf['handlers'] = [h for h in logger_conf.get('handlers', [])
                                     if h not in ['file', 'debug_file']]

# Apply development logging configuration
configure_dev_logging()

"""
django-meta settings
"""

META_SITE_DOMAIN = f"localhost:{env('HTTP_PORT_EXT', default=8000)}"
META_SITE_PROTOCOL = 'http'
logger.debug(f"META properties set for dev environment: {META_SITE_PROTOCOL} - {META_SITE_DOMAIN}")

"""
CSP Header settings
todo: delete after moving to test
"""

CSP_CONNECT_SRC += [
    "ws://localhost:8000",  # for local development
    "wss://www.food-nomad.com",  # for production if HTTPS
]

CSP_FONT_SRC += []
CSP_FRAME_ANCESTORS += []
CSP_IMG_SRC += []
CSP_SCRIPT_SRC += [
]

CSP_SCRIPT_SRC_ATTR += [
    #"'sha256-i0VzlRYnQ/QljkgFj6oliTN8F26nmhCmWxQSpbNc0Tg='", # whitelisting for inline bootstraps
]
CSP_STYLE_SRC += []
CSP_OBJECT_SRC += []
CSP_WHITELISTING += []

"""
SQLite Setup
# for alpine, use: SPATIALITE_LIBRARY_PATH = '/usr/lib/mod_spatialite.so'
"""

SPATIALITE_LIBRARY_PATH = env("SPATIALITE_LIBRARY_PATH", default='/usr/lib/x86_64-linux-gnu/mod_spatialite.so')

print(f"Database Configuration: {DATABASES}")
