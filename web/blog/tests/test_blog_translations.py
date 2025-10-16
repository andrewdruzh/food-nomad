# tests/test_blog_translations.py
import logging

from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.utils import translation

from blog.models import BlogPost

logger = logging.getLogger(__name__)

# Where your language utils are used (not defined!)
SIGNAL_MODULE = "main.i18n.signals"
MODEL_MODULE = "main.src.mixins.i18n_auto_detect_lang_and_set_slug"


@override_settings(LANGUAGE_CODE="en", LANGUAGES=[("en", "English"), ("de", "Deutsch")])
class BlogTranslationsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.User = get_user_model()
        cls.user = cls.User.objects.create_user(
            first_name="Jane",
            last_name="Doe",
            email="jane@example.com",
            password="testpass123"
        )

    def setUp(self):
        self.client = Client()
        self.client.force_login(self.user)
        translation.activate("en")  # ensure /en/ URLs

        # Payloads for the public "content" input
        self.blog_post_data_english = {
            "title": "Hello World!",
            "subtitle": "Hello Village",
            "content": "This is a test post. Don't worry about the content.",
            "status": 0,
            "author": self.user.id,
        }

        self.blog_post_data_german = {
            "title": "Hallo Welt!",
            "subtitle": "Hallo Dorf!",
            "content": "Dies ist ein Test-Beitrag. Keine Sorge um den Inhalt.",
            "status": 0,
            "author": self.user.id,
        }

    # Helper: create a BlogPost directly (bypasses views) when needed
    def _create_post(self, **overrides):
        defaults = dict(
            title="Draft",
            subtitle="",
            content="",
            status=0,
            author=self.user.id,
        )
        defaults.update(overrides)
        return BlogPost.objects.create(**defaults)

    # -----------------------
    # CREATION: DE -> EN
    # -----------------------
    @patch(f"{MODEL_MODULE}.get_language_from_text")
    @patch(f"{SIGNAL_MODULE}.translate_text")
    def test_create_german_content_autotranslates_to_english(self, mock_translate_text, mock_get_language_from_text):
        """
        Given German input content via 'content', we expect:
          - language = 'de'
          - original copied to content_de
          - translated value present in content_en (string, non-empty)
        """
        mock_get_language_from_text.return_value = "de"
        mock_translate_text.return_value = "Hello World (en)"

        payload = self.blog_post_data_german.copy()
        resp = self.client.post(reverse("create-blog-post"), data=payload)
        self.assertEqual(resp.status_code, 302, "Form likely invalid—check required fields")

        post = BlogPost.objects.latest("id")
        print(f"resp: {resp}, post.language: {post.language}, mock_get_language_from_text.return_value: {mock_get_language_from_text.return_value}")
        logger.info(f"MOCK: post.content_de: {post.content_de}, self.blog_post_data_german['content']: {self.blog_post_data_german['content']}")
        self.assertEqual(post.language, mock_get_language_from_text.return_value)
        self.assertEqual(post.content_de, self.blog_post_data_german["content"])
        self.assertTrue(post.content_en.strip(), "English translation must not be empty")

        mock_get_language_from_text.assert_called()
        logger.info(f"PASSED: test_create_german_content_autotranslates_to_english mock_get_language_from_text called")
        mock_translate_text.assert_called()
        logger.info(f"PASSED: test_create_german_content_autotranslates_to_english mock_translate_text called")

    # -----------------------
    # CREATION: EN -> DE
    # -----------------------
    @patch(f"{MODEL_MODULE}.get_language_from_text")
    @patch(f"{SIGNAL_MODULE}.translate_text")
    def test_create_english_content_autotranslates_to_german(self, mock_translate_text, mock_get_language_from_text):
        mock_get_language_from_text.return_value = "en"
        mock_translate_text.return_value = "Hallo Welt (de)"

        payload = self.blog_post_data_english.copy()
        resp = self.client.post(reverse("create-blog-post"), data=payload)
        self.assertEqual(resp.status_code, 302,"Form likely invalid—check required fields")
        logger.info(f"PASSED: status={resp.status_code}, content={resp.content}, resp={resp}")

        post = BlogPost.objects.latest("id")
        self.assertEqual(post.language, mock_get_language_from_text.return_value)
        logger.info(f"PASSED: language correctly set to 'en'")
        self.assertEqual(post.content_en, self.blog_post_data_english["content"])
        logger.info(f"PASSED: content_en correctly set: {post.content_en}, {self.blog_post_data_english['content']}")
        self.assertTrue(post.content_de.strip(), "German translation must not be empty")

        mock_get_language_from_text.assert_called()
        logger.info(f"PASSED: mock_get_language_from_text called")
        mock_translate_text.assert_called()
        logger.info(f"PASSED: mock_translate_text called")

    # ----------------------------------------------------------
    # UPDATE: Manual translation edit should NOT be overwritten
    # ----------------------------------------------------------
    @patch(f"{MODEL_MODULE}.get_language_from_text")
    @patch(f"{SIGNAL_MODULE}.translate_text")
    def test_edit_translation_then_save_does_not_overwrite_manual_translation(self, mock_translate_text, mock_get_language_from_text):
        """
        Scenario:
          1) Create DE post with auto-translation to EN.
          2) User edits content_en manually via update view.
          3) Subsequent save should NOT overwrite content_en via auto-translate.
        We assert translate() is NOT called on the update when translation is provided.
        """
        # Step 1: Create post with auto-translation
        mock_get_language_from_text.return_value = "de"
        mock_translate_text.return_value = "Auto EN v1"
        payload = self.blog_post_data_german.copy()

        resp = self.client.post(reverse("create-blog-post"), data=payload)
        self.assertEqual(resp.status_code, 302)

        post = BlogPost.objects.latest("id")
        self.assertEqual(post.language, "de")
        self.assertEqual(post.content_en, "Auto EN v1")

        # Step 2: Edit manually
        # Reset mocks so we can detect calls during the update only
        mock_get_language_from_text.reset_mock()
        mock_translate_text.reset_mock()

        # Manually edit the EN translation via the update view
        manual_en = "Manual English Translation"
        update_payload = {
            "title": post.title,
            "subtitle": post.subtitle or "",
            "status": post.status,
            # IMPORTANT: pass translation fields directly if your form exposes them
            "content_de": post.content_de,
            "content_en": manual_en,
        }

        resp2 = self.client.post(reverse("update-blog-post", args=[post.id]), data=update_payload)
        self.assertEqual(resp2.status_code, 200)

        post.refresh_from_db()
        self.assertEqual(post.content_en, manual_en)
        self.assertEqual(post.content_de, self.blog_post_data_german["content"])

        mock_translate_text.assert_not_called()
        mock_get_language_from_text.assert_not_called()

        # Step 3: Edit original DE again (translation should NOT be reset)
        new_original_de = "Hallo Welt (aktualisiert)"
        update_payload_2 = {
            "title": post.title,
            "subtitle": post.subtitle or "",
            "status": post.status,
            "content_de": new_original_de,
            "content_en": manual_en,  # keep manual translation
        }

        resp3 = self.client.post(reverse("update-blog-post", args=[post.id]), data=update_payload_2)
        self.assertEqual(resp3.status_code, 200)

        post.refresh_from_db()
        self.assertEqual(post.content_de, new_original_de)
        self.assertEqual(post.content_en, manual_en)
        mock_translate_text.assert_not_called()
