from .settings_base import  *

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = env("DJANGO_SECRET_KEY", default='test-^t9be5u*@-h1du)6ra4ndb$m))f3koux$kf_b(%$bviet')
ENCRYPT_KEY = env("ENCRYPT_KEY", default='test-^t9be5u*@-h1du)6ra4ndb$m))f3koux$kf_b(%$bviet')

ALLOWED_HOSTS += env("DJANGO_ALLOWED_HOSTS").split(" ")
ADMINS += [tuple(s.split(":")) for s in env("ADMINS").split(",")]
MANAGERS += [tuple(s.split(":")) for s in env("MANAGERS").split(",")]


CSRF_TRUSTED_ORIGINS += [
    'https://*.food-nomad.com/',
    'https://*.127.0.0.1',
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

SESSION_COOKIE_AGE = 1209600 # 2w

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
STATIC_URL = 'static/'
MEDIA_URL = 'media/'

STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')  # 'collectstatic' commands copies files to this directory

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
DEFENDER_REDIS_URL = f"redis://:{REDIS_PW}@{REDIS_HOST}:{REDIS_PORT}/0"

"""
ReCaptcha Settings
docs: https://cloud.google.com/recaptcha-enterprise/docs/instrument-web-pages
"""
RECAPTCHA_SITE_KEY = env('RECAPTCHA_SITE_KEY_PROD', default="SETTINGS_PROD")
RECAPTCHA_PROJECT_ID = env('RECAPTCHA_PROJECT_ID_PROD', default="SETTINGS_PROD")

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

LOGGING['loggers']['']['level'] = 'WARNING' # Don't set lower than 'INFO', as shell will be fludded.

# In your existing LOGGING dict, add a mail_admins handler:


# Attach it to the django.request logger so that 500-level errors get emailed:
# todo: fix "django.request" is an invalid keyword
#LOGGING['loggers']['django.request']['handlers'].append('mail_admins')
#LOGGING['loggers']['django.request']['level'] = 'ERROR'
#LOGGING['loggers']['django.request']['propagate'] = False

"""
Token Settings
"""

TOKEN_EXPIRY = 86400 # in seconds

"""
django-meta settings
"""

META_SITE_DOMAIN = 'food-nomad.com'
META_SITE_PROTOCOL = 'https'
logger.info(f"META properties set for test & prod environment: {META_SITE_PROTOCOL} - {META_SITE_DOMAIN}")
