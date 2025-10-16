#from email.policy import default

from django.utils.translation import gettext_lazy as _
from environ import Env
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

ENVIRONMENT = os.environ.get("ENVIRONMENT", None)

if ENVIRONMENT is None:
    raise RuntimeError("'ENVIRONMENT' variable is not set")

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = Env()

if ENVIRONMENT == 'dev':
    env.read_env(os.path.join("/", '.env'))
else:
    env.read_env(os.path.join(BASE_DIR, '.env'))

# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/4.0/howto/deployment/checklist/

DEBUG = env.bool('DEBUG', default=False)
# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")

SITE_ID=env.int("SITE_ID", default=1)

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]

CSRF_TRUSTED_ORIGINS = [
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

# Use the database-backed session engine
SESSION_ENGINE = 'django.contrib.sessions.backends.db'

# default session/cookie age
DEFAULT_SESSION_EXPIRY_TIMES = {'dev': 1209600,
                                'test': 7200,
                                'prod': 7200}

SESSION_COOKIE_AGE = 7200  # 2h

# 'remember_me' setting: how long shall a user stay logged in
REMEMBER_ME = 604800  # 1w

# Application definition
INSTALLED_APPS = [
    'daphne',  # must be first app to load
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.gis',
    'django.contrib.sessions',
    'django.contrib.sitemaps',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # my apps
    'blog.apps.BlogConfig',
    'user.apps.UsersConfig',
    'user_profile.apps.UserProfileConfig',
    'courses.apps.CoursesConfig',
    'dining_table.apps.DiningTableConfig',
    'dinner.apps.DinnerConfig',
    'main.apps.MainConfig',
    'menus.apps.MenusConfig',
    'rating_system.apps.RatingSystemConfig',
    'recipe.apps.RecipeConfig',
    'reservation.apps.ReservationConfig',
    "messaging.apps.MessagingConfig",

    # 3rd party apps
    'django_cleanup.apps.CleanupConfig',
    'django_htmx',
    'jquery',  # needed by: django-formset-js-improved
    'djangoformsetjs',  # needed by: django-formset-js-improved
    'ckeditor',  # wysiwig editor todo: remove and replace by django_ckeditor_5
    'ckeditor_uploader',  # wysiwig editor upload package todo: remove and replace by django_ckeditor_5
    #'django_ckeditor_5',  # wysiwig editor
    'six',
    'widget_tweaks',
    'debug_toolbar',
    'defender',  # django-defender to block brute force login attacks
    'taggit',
    'django_countries',
    #'cities',  # django-cities; need to run migrations as root
    'formtools',  # django-formtools for wizards
    'meta',  # django-meta -> SEO, JSON-LD
    'channels',
    'modeltranslation',
    'django.contrib.sites',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',

    # own middlewares
    "main.middleware.CSPMiddleware.CSPMiddleware",

    # 3rd party middlewares
    'django_htmx.middleware.HtmxMiddleware',
    'debug_toolbar.middleware.DebugToolbarMiddleware',
    'defender.middleware.FailedLoginMiddleware',
]

ROOT_URLCONF = 'core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'main.context_processor.debug',
                'main.context_processor.admin_url',
                'main.context_processor.recaptcha_setting',
            ],
        },
    },
]

WSGI_APPLICATION = 'core.wsgi.application'
ASGI_APPLICATION = 'core.asgi.application'

# Database
# https://docs.djangoproject.com/en/5.1/ref/settings/#databases

AUTH_USER_MODEL = 'user.User'


DATABASES = {
    "default": {
        "ENGINE": env("SQL_ENGINE", default="django.db.backends.sqlite3"),
        "NAME": env("DATABASE_NAME", default="db.sqlite3"),
        "USER": env("DATABASE_USER", default="user"),
        "PASSWORD": env("DATABASE_PASSWORD", default="password"),
        "HOST": env("DATABASE_HOST", default="localhost"),
        "PORT": int(env("DATABASE_PORT", default=5432)),
    }
}

"""
REDIS Settings
"""
# todo: Explain this step;
# todo: hash password to be reset for production

REDIS_PW = env('REDIS_PW')
REDIS_PORT = env('REDIS_PORT')
REDIS_HOST = env('REDIS_SERVICE', default='redis')

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': [],
    },
    'message_tracking': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': [],
    }
}

# Password Hashers login
# https://dev.to/ashraf_zolkopli/better-django-hasher-4418

PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher',
    'django.contrib.auth.hashers.Argon2PasswordHasher',
    'django.contrib.auth.hashers.BCryptSHA256PasswordHasher',
    'django.contrib.auth.hashers.ScryptPasswordHasher',
]

# Password validation
# https://docs.djangoproject.com/en/4.0/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {
            'min_length': 8,
        }
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

"""
i18n / Translations / Internationalization / Locale
"""
LANGUAGES = [
    ('en', _('English')),
    ('de', _('German')),
]

LOCALE_PATHS = [
    BASE_DIR / 'locale',  # Or os.path.join(BASE_DIR, 'locale') for older Django
]

LANGUAGE_CODE = 'en-uk'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True

MODELTRANSLATION_DEFAULT_LANGUAGE = LANGUAGE_CODE[:2]
MODELTRANSLATION_LANGUAGES = [code[:2] for code, _ in LANGUAGES]

DEEPL_API_KEY = env("DEEPL_API_KEY", default=None)
LIBRETRANSLATE_API_URL = env("LIBRETRANSLATE_API_URL", default="https://libretranslate.com")

"""
Static files (CSS, JavaScript, Images)
https://docs.djangoproject.com/en/4.0/howto/static-files/
"""

BASE_TEMPLATE = 'main/base.html'

STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')  # 'collectstatic' commands copies files to this directory
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')  # user-uploaded media files will be stored here.


STATICFILES_DIRS = [
    os.path.join(BASE_DIR, 'static'),
]

STATICFILES_FINDERS = [
    'django.contrib.staticfiles.finders.FileSystemFinder',
    'django.contrib.staticfiles.finders.AppDirectoriesFinder',
]

"""
Default primary key field type
https://docs.djangoproject.com/en/4.0/ref/settings/#default-auto-field
"""

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'home'
LOGOUT_REDIRECT_URL = 'home'

# Picture formats
PIC_FORMATS = {
    '200-43': (200, 160),
    '640-43': (640, 480),
    '1280-43': (1280, 960),
    '1280-11': (1280, 1280),
    '1920-43': (1920, 1440),
    '1920-169': (1920, 1080),
}

# Pricing settings todo: move to json file, db, etc.
FEE = {
    'NOMAD_FEE_STANDARD': 0.1,
    'NOMAD_FEE_PROMO': 0.0,
}

VAT = {
    'VAT_STANDARD': 0.081
}

# Email Backend Settings
EMAIL_BACKEND = env('EMAIL_BACKEND')
EMAIL_HOST = env('EMAIL_HOST')
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL')
EMAIL_HOST_USER = env('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD')
EMAIL_USE_TLS = env('EMAIL_USE_TLS', default=True)  # default port 587 for TLS
#EMAIL_USE_SSL = True  # use TLS or SSL. default port 465 for SSL
EMAIL_PORT = env('EMAIL_PORT', default=587)  # default: 25 (unsecured), 587 (tls), 465 (ssl)

# GeoDjango Libraries
#GDAL_LIBRARY_PATH = '/usr/lib/libgdal.so'  # for alpine
GDAL_LIBRARY_PATH = env('GDAL_LIBRARY_PATH', default='/usr/lib/x86_64-linux-gnu/libgdal.so')

"""
django-defender settings // protection vs. brute force login attempts
"""
DEFENDER_LOGIN_FAILURE_LIMIT = 5  # Default: 3
DEFENDER_USERNAME_FORM_FIELD = "email"  # Default: 'username'
DEFENDER_LOCKOUT_URL = "max-failed-login"

"""
CKEditor Setting
"""
#CKEDITOR_FILENAME_GENERATOR = 'main.src.file_processing.rename_file'
# todo: depricated package needs to be upgraded sometime

CKEDITOR_UPLOAD_PATH = "img/ckeditor/"

CKEDITOR_CONFIGS = {
    'default': {
        'toolbar_Basic': [
            ['Source', '-', 'Bold', 'Italic']
        ],
        'toolbar_YourCustomToolbarConfig': [
            {'name': 'document', 'items': ['Source', '-', 'Save', 'NewPage']},
            {'name': 'clipboard', 'items': ['Cut', 'Copy', 'Paste', '-', 'Undo', 'Redo']},
            {'name': 'editing', 'items': ['Find', 'Replace', '-']},
            '/',
            {'name': 'basicstyles',
             'items': ['Bold', 'Italic', 'Underline', '-', 'RemoveFormat']},
            {'name': 'paragraph',
             'items': ['NumberedList', 'BulletedList', '-', 'Outdent', 'Indent', '-', 'Blockquote', '-',
                       'JustifyLeft', 'JustifyCenter', 'JustifyRight', 'JustifyBlock', '-', 'BidiLtr', 'BidiRtl',
                       'Language']},
            {'name': 'links', 'items': ['Link', 'Unlink', 'Anchor']},
            {'name': 'insert',
             'items': ['Image', 'Flash', 'Table', 'HorizontalRule', 'Smiley', 'SpecialChar', 'PageBreak', 'Iframe']},
            '/',
            {'name': 'styles', 'items': ['Styles', 'Format', 'Font', 'FontSize']},
            {'name': 'colors', 'items': ['TextColor', 'BGColor']},
            {'name': 'tools', 'items': ['ShowBlocks']},
            '/',  # put this to force next toolbar on new line
        ],
        'toolbar': 'YourCustomToolbarConfig',  # put selected toolbar config here
        # 'toolbarGroups': [{ 'name': 'document', 'groups': [ 'mode', 'document', 'doctools' ] }],
        'height': 500,
        'width': '100%',
        # 'filebrowserWindowHeight': 725,
        # 'filebrowserWindowWidth': 940,
        # 'toolbarCanCollapse': True,
        # 'mathJaxLib': '//cdn.mathjax.org/mathjax/2.2-latest/MathJax.js?config=TeX-AMS_HTML',
        'tabSpaces': 4,
        'extraPlugins': ','.join([
            'uploadimage',  # the upload image feature
            # your extra plugins here
            'autolink',
            'autoembed',
            'embedsemantic',
            'autogrow',
            # 'devtools',
            'widget',
            'lineutils',
            'clipboard',
            'dialog',
            'dialogui',
            'elementspath'
        ]),
    }
}


"""
ReCaptcha Settings
docs: https://cloud.google.com/recaptcha-enterprise/docs/instrument-web-pages
"""
DISABLE_RECAPTCHA=env('DISABLE_RECAPTCHA', default=False)
RECAPTCHA_REQUIRED_SCORE = 0.65

"""
Taggit Configuration
"""
TAGGIT_CASE_INSENSITIVE = True


"""
django-cities Configuration
"""
# todo: django-cities not working
# If you want to override default download files
CITIES_FILES = {
    'city': {
        'filenames': ["CH.zip", "DE.zip", "NE.zip", "AT.zip",],
        'urls': ['http://download.geonames.org/export/dump/' + '{filename}']
    },
}

CITIES_VALIDATE_POSTAL_CODES = True
# Limit imported alternative names by languages/locales
CITIES_LOCALES = ['en', 'de', 'es']

# Limit Imported Postal Codes
CITIES_POSTAL_CODES = ['CH', 'DE', 'AT', 'NE', 'GB']

"""
LOGGING configuration

Log Levels:
    DEBUG: Detailed information, typically of interest only when diagnosing problems.
    INFO: Confirmation that things are working as expected.
    WARNING: An indication that something unexpected happened, or indicative of some problem in the near future (e.g., ‘disk space low’). The software is still working as expected.
    ERROR: Due to a more serious problem, the software has not been able to perform some function.
    CRITICAL: A very serious error, indicating that the program itself may be unable to continue running.
"""

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': os.path.join(BASE_DIR, 'debug.log'),
            'maxBytes': 2 * 1024 * 1024,  # 2MB
            'backupCount': 15,  # keep up to 15 old log files
            'formatter': 'verbose',
        },
        'console_debug': {
            'level': 'DEBUG',
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
        },
        'console_warning': {
            'level': 'WARNING',
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
        },
        'mail_admins': {
            'level': 'ERROR',
            'class': 'django.utils.log.AdminEmailHandler',
        }
    },
    'loggers': {
        # empty string '' (i.e. instead of 'django') makes a "catch all"
        # You can add 'myapp' with your actual app name
        'root': {
            'handlers': ['console_warning', 'file'],
            'level': 'WARNING',

        },
        '': {  # catches all not specified
            'handlers': ['console_warning', 'file'],
            'level': 'WARNING',
            'propagate': True,
        },
        'django': {
            'handlers': ['console_warning', 'file'],
            "level": os.getenv("DJANGO_LOG_LEVEL", "INFO"),
            'propagate': False,
        },
        'django.db.backends': {
            'handlers': ['console_warning', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'daphne.access': {
            'handlers': ['console_warning'],
            'level': 'WARNING',
            'propagate': False,
        },
        'daphne.server': {
            'handlers': ['console_warning', 'file'],
            'level': 'WARNING',
            'propagate': False,
        },
        'asyncio': {
            'handlers': ['console_warning', 'file'],
            'level': 'WARNING',
            'propagate': False,
        },
    },
}

ADMINS = []
MANAGERS = []

"""
IpWare Configuration
"""
IPWARE_TRUSTED_PROXY_LIST = ['172.31.0.8']

IPWARE_META_PRECEDENCE_ORDER = [
    'HTTP_X_FORWARDED_FOR',  # Similar to X_FORWARDED_TO
    'HTTP_X_REAL_IP',  # NGINX
    "REMOTE_ADDR",  # Default
]

"""
Configure Django to Use the Forwarded IP
"""
# Use the real IP address if behind a proxy
USE_X_FORWARDED_HOST = env.bool('USE_X_FORWARDED_HOST', default=False)  # To respect the `X-Forwarded-Host` header
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

"""
rating_system configuration
add database entries for ReviewAttributes class. these will be populated using

usage:
python manage.py makemigrations
python manage.py migrate
python manage.py populate_review_attributes
"""
REVIEW_ATTRIBUTES = [
    {"content_type": {"app_label": "user", "model": "user"}, "attribute": _("Hospitality"), "description": _("Rate how welcoming and friendly the host was"), "is_host": True},
    {"content_type": {"app_label": "user", "model": "user"}, "attribute": _("Communication"), "description": _("Assess the clarity and responsiveness of the host's communication"), "is_host": True},
    {"content_type": {"app_label": "user", "model": "user"}, "attribute": _("Cleanliness"), "description": _("Evaluate the cleanliness of the host's home or venue"), "is_host": True},
    {"content_type": {"app_label": "user", "model": "user"}, "attribute": _("Politeness"), "description": _("Assess the guest's manners and respect towards the host and other guests"), "is_host": False},
    {"content_type": {"app_label": "user", "model": "user"}, "attribute": _("Punctuality"), "description": _("Rate whether the guest arrived on time"), "is_host": False},
    {"content_type": {"app_label": "user", "model": "user"}, "attribute": _("Engagement"), "description": _("Evaluate how interactive and involved the guest was during the event"), "is_host": False},
    {"content_type": {"app_label": "user", "model": "user"}, "attribute": _("Guest Feedback"), "description": _("Tell us about your host"), "is_textual": True, "is_host": True},
    {"content_type": {"app_label": "user", "model": "user"}, "attribute": _("Host Feedback"), "description": _("Tell us about your guest"), "is_textual": True, "is_host": False},
    {"content_type": {"app_label": "menus", "model": "menu"}, "attribute": _("Variety"), "description": _("Assess the diversity of dishes and options available in the menu")},
    {"content_type": {"app_label": "menus", "model": "menu"}, "attribute": _("Presentation"), "description": _("Evaluate the visual appeal and plating of the dishes")},
    {"content_type": {"app_label": "menus", "model": "menu"}, "attribute": _("Taste"), "description": _("Rate the flavor and overall quality of the dishes")},
    {"content_type": {"app_label": "courses", "model": "course"}, "attribute": _("Portion Size"), "description": _("Assess whether the portion sizes were adequate")},
    {"content_type": {"app_label": "courses", "model": "course"}, "attribute": _("Creativity"), "description": _("Evaluate the innovation and originality of the course")},
    {"content_type": {"app_label": "courses", "model": "course"}, "attribute": _("Temperature"), "description": _("Rate if the course was served at the appropriate temperature")},
    {"content_type": {"app_label": "dinner", "model": "dinner"}, "attribute": _("Atmosphere"), "description": _("Evaluate the overall ambiance and setting of the dinner")},
    #{"content_type": {"app_label": "dinner", "model": "dinner"}, "attribute": _("Seating Arrangement"), "description": _("Assess the comfort and arrangement of seating")},
    {"content_type": {"app_label": "dinner", "model": "dinner"}, "attribute": _("Overall Experience"), "description": _("Rate the general satisfaction with the dinner event as a whole")},
    {"content_type": {"app_label": "dinner", "model": "dinner"}, "attribute": _("Overall Feedback"), "description": _("How did you experience the event? What do you want to point out?"), "is_textual": True},
]

"""
Token Settings
"""

# default session/cookie age
TOKEN_EXPIRY_TIMES = {'dev': 1209600,
                      'test': 86400,
                      'prod': 86400}

TOKEN_EXPIRY = 1209600

"""
django-meta settings
"""
# Default to development settings if ENVIRONMENT is not set or unknown
META_SITE_DOMAIN = f"localhost:{env('HTTP_PORT_EXT', default=8000)}"
META_SITE_PROTOCOL = 'http'
logger.debug(f"META properties set to default: {META_SITE_PROTOCOL} - {META_SITE_DOMAIN}")

# Additional django-meta settings if needed
#META_DEFAULT_KEYWORDS = ['default', 'keywords', 'for', 'your', 'site']
#META_DEFAULT_IMAGE = '/static/images/default.png'
META_USE_OG_PROPERTIES = True
META_USE_TWITTER_PROPERTIES = True
META_USE_GOOGLEPLUS_PROPERTIES = True

"""
channels configuration
"""

# Optionally, set up channel layers (for example, using Redis)
# todo: replace channels.layers and implement redis for production

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [f"redis://:{REDIS_PW}@{REDIS_HOST}:{REDIS_PORT}/0"],
        },
    },
}


"""
Celery settings
"""
CELERY_BROKER_URL = f"redis://:{REDIS_PW}@{REDIS_HOST}:{REDIS_PORT}/0"
CELERY_RESULT_BACKEND = f"redis://:{REDIS_PW}@{REDIS_HOST}:{REDIS_PORT}/0"
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'

# Celery Beat settings
CELERY_BEAT_SCHEDULE = {
    'sync_last_message_at_every_60_seconds': {
        'task': 'messaging.tasks.sync_last_message_at',
        'schedule': 60.0,  # Time in seconds
    },
    'send_initial_notification_at_every_60_seconds': {
        'task': 'messaging.tasks.send_initial_notification',
        'schedule': 6000000.0,  # Time in seconds
    },
}

# Optionally, configure timezone
CELERY_TIMEZONE = 'UTC'

"""
E-Mail Notification Settings
"""
NOTIFICATION_COOLDOWN = 4 * 24 * 3600  # 4 days

"""
Production Secrets
"""
ADMIN_URL = env("ADMIN_URL", default="admin")
SITEMAP_URL = env("SITEMAP_LOCATION", default="")

"""
CSP Header settings
"""

CSP_DEFAULT_SRC = ["'self'"]
CSP_SCRIPT_SRC = [
    "'self'",
    "'nonce-{nonce}'",  # `{nonce}` placeholder will be replaced dynamically
    f"http://localhost:{env('HTTP_PORT_EXT', default=8000)}",
    "http://localhost",
    "https://www.food-nomad.com",
    "https://unpkg.com",
    "https://cdn.jsdelivr.net",
    "https://cdnjs.cloudflare.com",
    "https://code.jquery.com",
    "https://www.google.com",
    "https://www.gstatic.com",
    "https://www.googleapis.com",
    "https://www.recaptcha.net",
    "'unsafe-hashes'",
    "'sha256-i0VzlRYnQ/QljkgFj6oliTN8F26nmhCmWxQSpbNc0Tg='",  # whitelisting for inline bootstraps
    "'sha256-c6FkKwij96FI3PU3/iczm/UEZl4YrHoOS5eqxNdDcEo='",  # whitelisting for ckeditor
    "'sha256-6wRdeNJzEHNIsDAMAdKbdVLWIqu8b6+Bs+xVNZqplQw='",  # allow jquery.formset inline eval block
    ]

CSP_SCRIPT_SRC_ATTR = [
    "'self'",
    "'unsafe-inline'", # todo: this bypasses CSP. review in future for better solution (18.07.2025)
    ]
CSP_STYLE_SRC = ["'self'", "'unsafe-inline'", "https://cdn.jsdelivr.net", "https://cdnjs.cloudflare.com", "http://localhost", "http://localhost:8000", "https://unpkg.com",]
CSP_IMG_SRC = ["'self'", "data:", "https://unpkg.com", "https://tile.openstreetmap.org",]
CSP_FONT_SRC = ["'self'", "https:"]
CSP_OBJECT_SRC = ["'none'"]
CSP_FRAME_ANCESTORS = ["'none'"]
CSP_UPGRADE_INSECURE_REQUESTS = True
CSP_FRAME_SRC = [
    "'self'",
    "https://www.google.com",
    "https://www.recaptcha.net",
]
CSP_CONNECT_SRC = [
    "'self'",
    "https://www.google.com",
    "https://www.gstatic.com",
    "https://www.recaptcha.net",
    # Local/dev and primary domain API endpoints and websockets
    f"http://localhost:{env('HTTP_PORT_EXT', default=8000)}",
    "http://localhost",
    "ws://localhost",
    "wss://localhost",
    "https://www.food-nomad.com",
    "ws://www.food-nomad.com",
    "wss://www.food-nomad.com",
    # Allow CDNs used by Leaflet and other libs to fetch source maps or dynamic assets
    "https://unpkg.com",
    "https://cdn.jsdelivr.net",
    "https://cdnjs.cloudflare.com",
]
CSP_WHITELISTING = [f"/{ADMIN_URL}/",]
