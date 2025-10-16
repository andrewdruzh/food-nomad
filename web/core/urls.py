from core.sitemaps import StaticViewSitemap, DinnerSitemap, BlogPostSitemap
from django.conf import settings
from django.conf.urls.static import static
from django.conf.urls.i18n import i18n_patterns
from django.urls import path, include
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap


app_patterns = [
    # url patterns from the apps
    path('', include('blog.urls')),
    path('', include('courses.urls')),
    path('', include('dining_table.urls')),
    path('', include('dinner.urls')),
    path('', include('main.urls')),
    path('', include('menus.urls')),
    path('', include('messaging.urls')),
    path('', include('rating_system.urls')),
    path('', include('reservation.urls')),
    path('', include('user.urls')),
    path('', include('user_profile.urls')),
]

"""
Sitemap URL
"""

static_sitemaps = {
    "static": StaticViewSitemap,
}

content_sitemaps = {
    "dinners": DinnerSitemap,
    "blogposts": BlogPostSitemap,
}

sitemap_patterns = [
    path(f"main/{settings.SITEMAP_URL}/sitemap.xml", sitemap, {"sitemaps": content_sitemaps, "template_name": "main/core/sitemaps/sitemap.xml"}, name="content-sitemap"),
    path("sitemap.xml", sitemap, {"sitemaps": static_sitemaps, "template_name": "main/core/sitemaps/sitemap.xml"}, name="static-sitemap"),
]

# Internationalization / Locales
urlpatterns = i18n_patterns(*app_patterns) + sitemap_patterns

"""
If in production, static files and media is hosted externally (AWS, etc.)
"""
if settings.ENVIRONMENT == 'dev':
    # dev environment
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )
