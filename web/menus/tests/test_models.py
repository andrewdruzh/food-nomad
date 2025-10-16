from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.contrib.auth import get_user_model

from menus.models import Menu, MenuPicture, MenuItem
from courses.models import Course, CoursePicture

import uuid

User = get_user_model()


class MenuModelsTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="test@example.com", first_name="Test", last_name="User")
        self.course = Course.objects.create(
            creator=self.user,
            name="Test Course",
            price=10
        )
        self.menu = Menu.objects.create(
            creator=self.user,
            name="Test Menu"
        )

    # ---------- Field & Constraints ----------

    def test_required_fields_validation(self):
        menu = Menu(creator=self.user)
        with self.assertRaises(ValidationError):
            menu.full_clean()

    # ---------- Custom Save Behavior ----------

    def test_slug_is_generated_and_unique(self):
        m1 = Menu.objects.create(creator=self.user, name="Menu Slug one")
        m2 = Menu.objects.create(creator=self.user, name="Menu Slug two")
        self.assertNotEqual(m1.slug, m2.slug)

    # ---------- on_delete behavior ----------

    def test_delete_menu_cascades_to_menu_picture_and_menu_item(self):
        mp = MenuPicture.objects.create(menu=self.menu)
        mi = MenuItem.objects.create(
            menu=self.menu,
            course=self.course,
            course_type=MenuItem.CourseType.MAIN,
            course_position=1
        )
        self.menu.delete()
        self.assertFalse(MenuPicture.objects.filter(pk=mp.pk).exists())
        self.assertFalse(MenuItem.objects.filter(pk=mi.pk).exists())

    def test_delete_menu_does_not_delete_courses(self):
        MenuItem.objects.create(
            menu=self.menu,
            course=self.course,
            course_type=MenuItem.CourseType.MAIN,
            course_position=1
        )
        self.menu.delete()
        self.assertTrue(Course.objects.filter(pk=self.course.pk).exists())

    def test_delete_course_sets_menuitem_course_to_null(self):
        mi = MenuItem.objects.create(
            menu=self.menu,
            course=self.course,
            course_type=MenuItem.CourseType.MAIN,
            course_position=1
        )
        self.assertTrue(MenuItem.objects.filter(pk=mi.pk).exists())

        self.course.delete()

        mi.refresh_from_db()

        self.assertIsNone(mi.course)

    # ---------- Sanity checks ----------

    def test_sanity_course_deletion_leaves_menuitem_with_null_course(self):
        mi = MenuItem.objects.create(
            menu=self.menu,
            course=self.course,
            course_type=MenuItem.CourseType.MAIN,
            course_position=1
        )
        self.assertTrue(MenuItem.objects.filter(pk=mi.pk).exists())

        self.course.delete()
        mi.refresh_from_db()
        self.assertIsNone(mi.course)
