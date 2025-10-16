# core/sitemaps.py
import django
from django.contrib import sitemaps
from django.contrib.sites.models import Site
from django.urls import reverse
from django.utils import translation
from django.conf import settings

# import models
from dinner.models import Dinner
from blog.models import BlogPost


class SitemapMixin(sitemaps.Sitemap):
    protocol = 'http' if getattr(settings, "ENVIRONMENT", "") == "dev" else 'https'
    i18n = True
    alternates = True
    x_default = True


class StaticViewSitemap(SitemapMixin):
    priority = 0.5
    changefreq = "monthly"

    def items(self):
        return ["home", "contact", "about", "privacy"]

    def location(self, item):
        return reverse(item)


class DinnerSitemap(SitemapMixin):

    priority = 1.0
    changefreq = "daily"

    def items(self):
        return Dinner.objects.filter_active_dinners()

    def lastmod(self, obj):
        last_review_date = obj.reviews.all().order_by("updated_at")
        dinner_updated_at = obj.updated_at

        return dinner_updated_at

    def get_dinner_images(self, dinner):
        images = []
        dinner_images = dinner.dinnerpicture_set.all()
        for image in dinner_images:
            images.append({
                'loc': image.url,  # URL of the image
                'caption': image.caption,  # Caption of the image
                'title': image.title,  # Title of the image
            })
        return images



class DinnerImagesSitemap(SitemapMixin):
    priority = 1.0
    changefreq = "daily"

    def items(self):
        return Dinner.objects.filter_active_dinners()

    def lastmod(self, obj):
        return obj.updated_at


class BlogPostSitemap(SitemapMixin):

    priority = 1.0
    changefreq = "daily"

    def items(self):
        return BlogPost.objects.filter_published_blog_posts()

    def lastmod(self, obj):
        return obj.updated_at
