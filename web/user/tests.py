from django.contrib.auth import get_user_model
from django.test import TestCase
from main.tests.test_base import BaseTestCase

User = get_user_model()


class UsersManagersTests(BaseTestCase):

    def test_create_user(self):
        self.assertEqual(self.guest.email, self.guest_login_credentials['email'])
        self.assertTrue(self.guest.is_active)
        self.assertFalse(self.guest.staff)
        self.assertFalse(self.guest.superuser)

        try:
            # username is None for the AbstractUser option
            # username does not exist for the AbstractBaseUser option
            self.assertIsNone(self.guest.username)
        except AttributeError:
            pass
        with self.assertRaises(TypeError):
            User.objects.create_user()
        with self.assertRaises(TypeError):
            User.objects.create_user(email='')
        with self.assertRaises(ValueError):
            User.objects.create_user(email='', first_name='Test', last_name='User', password="foo")

    def test_create_superuser(self):
        self.assertEqual(self.admin_user.email, self.admin_user_login_credentials['email'])
        self.assertTrue(self.admin_user.is_active)
        self.assertTrue(self.admin_user.staff)
        self.assertTrue(self.admin_user.superuser)
        try:
            # username is None for the AbstractUser option
            # username does not exist for the AbstractBaseUser option
            self.assertIsNone(self.admin_user.username)
        except AttributeError:
            pass
        with self.assertRaises(ValueError):
            User.objects.create_superuser(email='', password='foo', first_name='TestAdmin', last_name='AdminUser')
