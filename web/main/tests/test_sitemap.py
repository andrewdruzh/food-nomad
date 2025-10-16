import logging
from .test_base import BaseTestCase
from django.conf import settings
from django.test import Client
from django.urls import reverse

from core.sitemaps import BlogPostSitemap, DinnerSitemap, StaticViewSitemap
from blog.models import BlogPost
from dinner.models import Dinner

logger = logging.getLogger(__name__)


class SitemapGenerationTests(BaseTestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        # Make sure at least one of each content exists!
        cls.blog = BlogPost.objects.create(
            author=cls.author_user,
            title="English Blog Post",
            content="This is a test blog post",
            status=1,
        )

    def test_blogpost_sitemap_multilingual(self):
        s = BlogPostSitemap()
        urls = s.get_urls()
        lang_codes = [code for code, _ in settings.LANGUAGES]

        # For each language, there should be a URL for every blog post
        for lang in lang_codes:
            found = any(f'/{lang}/blog/' in url['location'] for url in urls)
            self.assertTrue(found, f"No blog URL found for language {lang}")

        # Don't check alternates in the URL dict! Django handles this in the XML.

        [logger.debug(f"Unittest --> BlogPost Sitemap URL: {url['location']}") for url in urls]
        logger.info("SUCCESS: test_blogpost_sitemap_multilingual")

    def test_dinner_sitemap_multilingual(self):
        s = DinnerSitemap()
        urls = s.get_urls()
        lang_codes = [code for code, _ in settings.LANGUAGES]

        for lang in lang_codes:
            found = any(f'/{lang}/dinner/' in url['location'] for url in urls)
            self.assertTrue(found, f"No dinner URL found for language {lang}")

        [logger.debug(f"Unittest --> Dinner Sitemap URL: {url['location']}") for url in urls]
        logger.info("SUCCESS: test_dinner_sitemap_multilingual")

    def test_static_sitemap_multilingual(self):
        s = StaticViewSitemap()
        urls = s.get_urls()
        lang_codes = [code for code, _ in settings.LANGUAGES]
        for lang in lang_codes:
            found = any(f'/{lang}/' in url['location'] for url in urls)
            self.assertTrue(found, f"No static URL found for language {lang}")
        logger.info("SUCCESS: test_static_sitemap_multilingual")

    def test_sitemap_xml_served(self):
        client = Client()
        sitemap_path_names = ["content-sitemap", "static-sitemap"]

        for path_name in sitemap_path_names:
            response = client.get(reverse(path_name))
            self.assertEqual(response.status_code, 200)
            content = response.content.decode()

            self.assertIn('<urlset', content)
            # Check for alternates *in the XML output*, not in the Python dict!
            try:
                self.assertIn('xhtml:link rel="alternate"', content)
            except AssertionError as e:
                blogs = BlogPost.objects.all()
                dinners = Dinner.objects.all()

                for blog in blogs:
                    if blog.status != 1:
                        raise AssertionError("AssertionError: invalid blog status. only active posts are submitted to sitemap.xml")
                for dinner in dinners:
                    if dinner.status != 1:
                        raise AssertionError("AssertionError: invalid dinner status. only active dinners are submitted to sitemap.xml")
                raise AssertionError("AssertionError: testing sitemap.xml failed")

            # Check each language code is used as a hreflang in the XML
            for lang, _ in settings.LANGUAGES:
                self.assertIn(f'hreflang="{lang}"', content), "hreflang not properly set in sitemap"
                self.assertNotIn('href=""', content), "href not properly set in sitemap"
                self.assertNotIn('<loc>{{ url.location }}</loc>', content), "<loc> not properly set in sitemap"
                self.assertNotIn('<changefreq></changefreq>', content), "<changefreq> not properly set in sitemap"
                self.assertNotIn('<priority></priority>', content), "<priority> not properly set in sitemap"
            logger.info(f"SUCCESS: test_sitemap_xml_served --> url")
