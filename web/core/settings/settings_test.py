from .settings_base import  *

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = env("DJANGO_SECRET_KEY", default='test-^t9be5u*@-h1du)6ra4ndb$m))f3koux$kf_b(%$bviet')
ENCRYPT_KEY = env("ENCRYPT_KEY", default='test-^t9be5u*@-h1du)6ra4ndb$m))f3koux$kf_b(%$bviet')

ALLOWED_HOSTS += env("DJANGO_ALLOWED_HOSTS").split(" ")
ADMINS += [tuple(s.split(":")) for s in env("ADMINS").split(",")]
MANAGERS += [tuple(s.split(":")) for s in env("MANAGERS").split(",")]

# add apps and middleware, which should be tested
INSTALLED_APPS += [
] # todo: move to settings_base.py once tested and merged into 'main'

MIDDLEWARE += [] # todo: move to settings_base.py once tested and merged into 'main'

"""
i18n / Translations / Internationalization / Locale
"""
LANGUAGES += [
    #('ko-kr', _('Korean')),
    #('hu-hu', _('Hungarian')),
    #('es-es', _('Spanish')),
]

CSRF_TRUSTED_ORIGINS += [
    'https://*.food-nomad.com/testnomad',
    'https://*.127.0.0.1/testnomad',
]

"""
SESSIONS SETTINGS
The age of session cookies, in seconds. Values are stored & overridden with SESSION_COOKIE_AGE variable
(Default: 1209600 (2 weeks, in seconds)

2w: 1209600
1w: 604800
72h: 86400
48h: 86400
24h: 86400
2h: 7200
1h: 3600
"""

SESSION_COOKIE_AGE = 86400 # 24h

# Enforce Secure Cookies
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_SECURE = True

# 'remember_me' setting: how long shall a user stay logged in
REMEMBER_ME = 604800 # 1w

"""
REDIS Settings
"""
CACHES['default']['LOCATION'] = [f'redis://:{REDIS_PW}@{REDIS_HOST}:{REDIS_PORT}/0']
CACHES['message_tracking']['LOCATION'] = [f'redis://:{REDIS_PW}@{REDIS_HOST}:{REDIS_PORT}/1']

"""
STATIC Files Settings
"""
STATIC_URL = 'static_test/'
MEDIA_URL = 'media_test/'

STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')  # 'collectstatic' commands copies files to this directory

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
#DEFENDER_BEHIND_REVERSE_PROXY = True  # Set to True if you're behind a reverse proxy # todo: test and delete or uncomment
#DEFENDER_REVERSE_PROXY_HEADER = 'HTTP_X_FORWARDED_FOR'  # Default header used by most proxies # todo: test and delete or uncomment
DEFENDER_REDIS_URL = f"redis://:{REDIS_PW}@{REDIS_HOST}:{REDIS_PORT}/0"

"""
ReCaptcha Settings
docs: https://cloud.google.com/recaptcha-enterprise/docs/instrument-web-pages
"""
RECAPTCHA_SITE_KEY = env('RECAPTCHA_SITE_KEY_TEST', default="SETTINGS_TEST")
RECAPTCHA_PROJECT_ID = env('RECAPTCHA_PROJECT_ID_TEST', default="SETTINGS_TEST")

"""
LOGGING configuration

Don't set lower than 'INFO', as shell will be fludded.

Log Levels:
    DEBUG: Detailed information, typically of interest only when diagnosing problems.
    INFO: Confirmation that things are working as expected.
    WARNING: An indication that something unexpected happened, or indicative of some problem in the near future (e.g., ‘disk space low’). The software is still working as expected.
    ERROR: Due to a more serious problem, the software has not been able to perform some function.
    CRITICAL: A very serious error, indicating that the program itself may be unable to continue running.
"""

if env("LOG_TO_FILE", default=True) is False:
    # Disable logging to file (i.e. in Dev or Test environments)
    # Remove 'file' handler from all loggers and handlers dict
    LOGGING['handlers'].pop('file', None)
    for logger_name, logger_conf in LOGGING['loggers'].items():
        logger_conf['handlers'] = [h for h in logger_conf['handlers'] if h != 'file']

LOGGING['handlers']['file']['level'] = 'ERROR'
LOGGING['handlers']['console_debug'] = {'level': 'INFO',
                                        'class': 'logging.StreamHandler',
                                        'formatter': 'simple',
                                        }

LOGGING['loggers']['']['level'] = 'INFO'
LOGGING['loggers']['django']['propagate'] = True
LOGGING['loggers']['django']['handlers'] = ['console_debug', 'file']

FORCE_SCRIPT_NAME = '/testnomad' # needed for nginx and i18n to work in testing

"""
django-meta settings
"""
META_SITE_DOMAIN = 'food-nomad.com'
META_SITE_PROTOCOL = 'https'
logger.info(f"META properties set for test & prod environment: {META_SITE_PROTOCOL} - {META_SITE_DOMAIN}")

"""
CSP Header settings
todo: delete after moving to test
"""

CSP_CONNECT_SRC += [
    "ws://localhost:8000",  # for local development
    "wss://www.food-nomad.com",  # for production if HTTPS
]

CSP_SCRIPT_SRC += []
CSP_STYLE_SRC += []
CSP_IMG_SRC += []
CSP_FONT_SRC += []
CSP_OBJECT_SRC += []
CSP_FRAME_ANCESTORS += []
CSP_SCRIPT_SRC += []

CSP_SCRIPT_SRC_ATTR += [
    #"'sha256-i0VzlRYnQ/QljkgFj6oliTN8F26nmhCmWxQSpbNc0Tg='", # whitelisting for inline bootstraps
]
CSP_STYLE_SRC += []
CSP_OBJECT_SRC += []
CSP_WHITELISTING += []
