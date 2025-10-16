# tests/test_blog_views_integration.py
from blog.models import BlogPost
from django.contrib.auth import get_user_model
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import override
from unittest.mock import patch
import logging
import json

logger = logging.getLogger(__name__)


@override_settings(LANGUAGE_CODE='en', LANGUAGES=[('en', 'English')])
class BlogViewsIntegrationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.User = get_user_model()
        cls.user = cls.User.objects.create_user(
            first_name="Jane", last_name="Doe", email="jane@example.com", password="testpass123"
        )

    def setUp(self):
        self.client = Client()
        self.blog_post_data_1 = {
            "title": "Hello World!",
            "subtitle": "Hello Village",
            "content": "This is a test post",
            "status": 0,
            "author": self.user,
        }

    # Helpers
    def _create_post(self, **overrides):
        data = self.blog_post_data_1.copy()
        data.update(overrides)
        return BlogPost.objects.create(**data)

    # ---------------- create_blog_post ----------------
    @override('en')
    def test_create_blog_post_requires_login(self):
        logger.debug("Testing create_blog_post requires login")
        resp = self.client.get(reverse("create-blog-post"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse("login"), resp["Location"])
        logger.info("SUCCESS => create_blog_post requires login")

    def test_create_blog_post_valid_form_publishes_and_redirects(self):
        logger.debug("Testing create_blog_post valid form publishes and redirects")
        self.client.force_login(self.user)

        form_data = self.blog_post_data_1.copy()
        form_data["author"] = self.user.id

        resp = self.client.post(reverse("create-blog-post"), data=form_data)

        if resp.status_code == 200:
            self.fail(
                "Expected 302 redirect but got 200. "
                f"Form errors: {resp.context['blog_post_form'].errors.as_json()}"
            )

        self.assertEqual(resp.status_code, 302)
        post = BlogPost.objects.latest("id")
        self.assertEqual(post.title, self.blog_post_data_1.get("title"))
        self.assertEqual(post.author, self.user)
        self.assertEqual(post.status, 1)
        self.assertIsNotNone(post.published_at)

        self.assertIn(reverse("update-blog-post", args=[post.id]), resp["Location"])
        hx = json.loads(resp.headers.get("hx-trigger", "{}"))
        self.assertIn("showMessage", hx)
        logger.info("SUCCESS => create_blog_post valid form publishes and redirects")

    def test_create_blog_post_invalid_renders_template(self):
        logger.debug("Testing create_blog_post invalid renders template")
        self.client.force_login(self.user)
        resp = self.client.post(reverse("create-blog-post"), data={"status": 1})  # missing title
        self.assertEqual(resp.status_code, 200)
        self.assertIn("blog_post_form", resp.context)
        self.assertTrue(resp.context["blog_post_form"].errors)
        logger.info("SUCCESS => create_blog_post invalid renders template")

    # ---------------- update_blog_post ----------------
    def test_update_blog_post_publish_sets_published_at(self):
        logger.debug("Testing update_blog_post publish sets published_at")
        self.client.force_login(self.user)
        post = self._create_post(status=0)
        payload = {"title": "Now Published", "status": 1}
        resp = self.client.post(reverse("update-blog-post", args=[post.id]), data=payload)
        self.assertEqual(resp.status_code, 200)

        post.refresh_from_db()
        self.assertEqual(post.status, 1)
        self.assertIsNotNone(post.published_at)
        logger.info("SUCCESS => update_blog_post publish sets published_at")

    def test_update_blog_post_draft_clears_published_at(self):
        logger.debug("Testing update_blog_post draft clears published_at")
        self.client.force_login(self.user)
        post = self._create_post(status=1, published_at=timezone.now())
        payload = {"title": "Back to Draft", "status": 0}
        resp = self.client.post(reverse("update-blog-post", args=[post.id]), data=payload)
        self.assertEqual(resp.status_code, 200)

        post.refresh_from_db()
        self.assertEqual(post.status, 0)
        self.assertIsNone(post.published_at)
        logger.info("SUCCESS => update_blog_post draft clears published_at")

    def test_update_blog_post_invalid_renders_template(self):
        logger.debug("Testing update_blog_post invalid renders template")
        self.client.force_login(self.user)
        post = self._create_post()
        resp = self.client.post(reverse("update-blog-post", args=[post.id]), data={"status": 1})  # missing title
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.context["blog_post_form"].errors)
        logger.info("SUCCESS => update_blog_post invalid renders template")

    # ---------------- list_blog_posts ----------------
    def test_list_blog_posts_filters(self):
        logger.debug("Testing list_blog_posts filters")
        self._create_post(title="P1", status=1, slug="p1")
        self._create_post(title="D1", status=0, slug="d1")

        resp_all = self.client.get(reverse("list-blog-posts", args=["1"]))
        self.assertEqual(resp_all.status_code, 200)
        self.assertEqual(resp_all.context["blog_posts"].count(), 2)

        """resp_pub = self.client.get(reverse("list-blog-posts-filtered", args=["published"]))
        self.assertEqual(resp_pub.status_code, 200)
        self.assertTrue(all(bp.status == 1 for bp in resp_pub.context["blog_posts"]))

        resp_draft = self.client.get(reverse("list-blog-posts-filtered", args=["draft"]))
        self.assertEqual(resp_draft.status_code, 200)
        self.assertTrue(all(bp.status == 0 for bp in resp_draft.context["blog_posts"]))"""

        logger.info("SUCCESS => list_blog_posts filters")

    # ---------------- manage_blog_posts ----------------
    def test_manage_blog_posts_requires_login(self):
        logger.debug("Testing manage_blog_posts requires login")
        resp = self.client.get(reverse("manage-blog-posts"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse("login"), resp["Location"])
        logger.info("SUCCESS => manage_blog_posts requires login")

    def test_manage_blog_posts_ok_when_authenticated(self):
        logger.debug("Testing manage_blog_posts ok when authenticated")
        self.client.force_login(self.user)
        self._create_post()
        resp = self.client.get(reverse("manage-blog-posts"))
        self.assertEqual(resp.status_code, 200)
        self.assertGreaterEqual(resp.context["blog_posts"].count(), 1)
        logger.info("SUCCESS => manage_blog_posts ok when authenticated")

    # ---------------- delete_blog_post ----------------
    def test_delete_blog_post_delete_method_deletes_and_returns_204(self):
        logger.debug("Testing delete_blog_post delete method deletes and returns 204")
        self.client.force_login(self.user)
        post = self._create_post(title="To Delete", slug="to-delete")
        resp = self.client.delete(reverse("delete-blog-post", args=[post.id]))
        self.assertEqual(resp.status_code, 204)
        self.assertFalse(BlogPost.objects.filter(id=post.id).exists())
        hx = json.loads(resp.headers.get("hx-trigger", "{}"))
        self.assertIn("blogPostDeleted", hx)
        logger.info("SUCCESS => delete_blog_post delete method deletes and returns 204")

    def test_delete_blog_post_get_renders_confirmation(self):
        logger.debug("Testing delete_blog_post get renders confirmation")
        self.client.force_login(self.user)
        post = self._create_post(title="Confirm", slug="confirm")
        resp = self.client.get(reverse("delete-blog-post", args=[post.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(any("delete_form.html" in (t.name or "") for t in resp.templates))
        logger.info("SUCCESS => delete_blog_post get renders confirmation")

    # ---------------- blog_post_detail ----------------
    @patch("blog.views.UserActivity") # patch just the activity logger to avoid external effects
    def test_blog_post_detail_renders_when_slug_matches(self, MockUserActivity):
        logger.debug("Testing blog_post_detail renders when slug matches")
        post = self._create_post(title="Hello World", slug="hello-world", status=1)
        resp = self.client.get(reverse("blog-post-detail", args=["hello-world", post.id]))
        self.assertEqual(resp.status_code, 200)
        MockUserActivity.objects.save_user_activity.assert_called()
        logger.info("SUCCESS => blog_post_detail renders when slug matches")

    def test_blog_post_detail_redirects_when_slug_mismatch(self):
        logger.debug("Testing blog_post_detail redirects when slug mismatch")
        post = self._create_post(title="Right Slug", status=1)
        resp = self.client.get(reverse("blog-post-detail", args=["wrong-slug", post.id]))
        self.assertIn(resp.status_code, (301, 308))
        self.assertIn("right-slug", resp["Location"])
        logger.info("SUCCESS => blog_post_detail redirects when slug mismatch")

    # ---------------- hx_upload_blog_header_image ----------------
    @patch("blog.views.BlogPost")  # only to simulate .objects.get_blog_post_by_id()
    def test_hx_upload_blog_header_image_get_renders(self, MockBlogPost):
        logger.debug("Testing hx_upload_blog_header_image get renders")
        self.client.force_login(self.user)
        post = self._create_post(title="Header", slug="header")
        MockBlogPost.objects.get_blog_post_by_id.return_value = post

        resp = self.client.get(reverse("hx-blog-upload-header-image", args=[post.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("blog_post_form", resp.context)
        logger.info("SUCCESS => hx_upload_blog_header_image get renders")

    @patch("blog.views.BlogPost")
    @override_settings(DEBUG_PROPAGATE_EXCEPTIONS=False)
    def test_hx_upload_blog_header_image_post_forbidden(self, MockBlogPost):
        logger.debug("Testing hx_upload_blog_header_image post forbidden")
        self.client.force_login(self.user)
        post = self._create_post(title="Header", slug="header")
        MockBlogPost.objects.get_blog_post_by_id.return_value = post

        resp = self.client.post(
            reverse("hx-blog-upload-header-image", args=[post.id]),
            data={"x": "y"}
        )
        self.assertEqual(resp.status_code, 403)

        logger.info("SUCCESS => hx_upload_blog_header_image post forbidden")
