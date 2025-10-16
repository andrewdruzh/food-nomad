from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.contrib.auth import get_user_model

from courses.models import Course, CoursePicture

User = get_user_model()


class CourseModelsTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="test@example.com", first_name="Test", last_name="User")
        self.course = Course.objects.create(
            creator=self.user,
            name="Test Course",
            price=10
        )

    # ---------- Field & Constraints ----------

    def test_required_fields_validation(self):
        course = Course(creator=self.user)
        with self.assertRaises(ValidationError):
            course.full_clean()

    def test_price_must_be_non_negative(self):
        course = Course(
            creator=self.user,
            name="Negative Price Test",
            price=-5
        )
        with self.assertRaises(ValidationError):
            course.full_clean()

    def test_unique_constraint_course_name_creator(self):
        course1 = Course.objects.create(
            creator=self.user,
            name="Unique Name Test"
        )
        with self.assertRaises((IntegrityError, ValidationError)):
            Course.objects.create(
                creator=self.user,
                name="Unique Name Test"
            )

    def test_unique_constraint_public_course_name(self):
        course1 = Course.objects.create(
            creator=self.user,
            name="Public Name Test",
            public=True
        )
        with self.assertRaises((IntegrityError, ValidationError)):
            Course.objects.create(
                creator=self.user,
                name="Public Name Test",
                public=True
            )

    # ---------- Custom Save Behavior ----------

    def test_slug_is_generated_and_unique(self):
        c1 = Course.objects.create(creator=self.user, name="Slug Test one")
        c2 = Course.objects.create(creator=self.user, name="Slug Test two")
        self.assertTrue(c1.slug)
        self.assertTrue(c2.slug)
        self.assertNotEqual(c1.slug, c2.slug)

    # ---------- on_delete behavior ----------

    def test_delete_course_cascades_to_course_picture(self):
        cp = CoursePicture.objects.create(course=self.course)
        self.course.delete()
        self.assertFalse(CoursePicture.objects.filter(pk=cp.pk).exists())
