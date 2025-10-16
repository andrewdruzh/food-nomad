from django.test import TestCase, RequestFactory
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser

from menus.models import Menu, MenuItem
from menus.forms import MenuItemForm
from courses.models import Course
from main.choices import CourseType
import logging

logger = logging.getLogger(__name__)

User = get_user_model()


class MenuItemFormTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='testuser@example.com',
            first_name='Test',
            last_name='User',
            password='pass'
        )
        self.existing_course = Course.objects.create(
            name='Existing Course',
            creator=self.user,
            type=CourseType.STARTER,
            description='Desc',
            price=10.0,
        )
        self.menu = Menu.objects.create(name='Test Menu', creator=self.user)
        self.factory = RequestFactory()

    def create_mock_request(self, user=None):
        """Create a mock request with specified user"""
        request = self.factory.post('/')
        request.user = user if user is not None else AnonymousUser()
        return request

    def test_form_with_existing_course_id(self):
        data = {
            'course': str(self.existing_course.id),
            'course_name': '',
            'course_type': CourseType.STARTER.value,
            'description': 'Test description',
            'price': 15,
        }
        request = self.create_mock_request(self.user)
        form = MenuItemForm(data=data, request=request)
        if not form.is_valid():
            logger.debug(form.errors)
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['course'], self.existing_course)

    def test_form_create_course_no_user(self):
        data = {
            'course': '',
            'course_name': 'New Course',
            'course_type': CourseType.STARTER.value,
            'description': 'New desc',
            'price': 20,
        }
        request = self.create_mock_request(AnonymousUser())
        form = MenuItemForm(data=data, request=request)
        self.assertFalse(form.is_valid())
        self.assertIn('course_name', form.errors)
        self.assertIn("user not logged in", form.errors['course_name'][0])

    def test_form_create_course_authenticated(self):
        data = {
            'course': '',
            'course_name': 'Brand New Course',
            'course_type': CourseType.STARTER.value,
            'description': 'Some description',
            'price': 30,
        }
        request = self.create_mock_request(self.user)
        form = MenuItemForm(data=data, request=request)
        self.assertTrue(form.is_valid())
        new_course = form.cleaned_data['course']
        self.assertIsInstance(new_course, Course)
        self.assertEqual(new_course.name, 'Brand New Course')
        self.assertEqual(new_course.creator, self.user)

    def test_form_create_course_name_duplicate(self):
        data = {
            'course': '',
            'course_name': self.existing_course.name,
            'course_type': CourseType.STARTER.value,
            'description': 'Duplicate desc',
            'price': 40,
        }
        request = self.create_mock_request(self.user)
        form = MenuItemForm(data=data, request=request)
        self.assertFalse(form.is_valid())
        self.assertIn('course_name', form.errors)
        self.assertIn("already in use", form.errors['course_name'][0])

    def test_form_missing_course_and_course_name(self):
        data = {
            'course': '',
            'course_name': '',
            'course_type': CourseType.STARTER.value,
            'description': 'Desc',
            'price': 10,
        }
        request = self.create_mock_request(self.user)
        form = MenuItemForm(data=data, request=request)
        self.assertFalse(form.is_valid())
        self.assertIn('course', form.errors)

    def test_valid_form_update(self):
        menu_item = MenuItem.objects.create(
            course=self.existing_course,
            menu=self.menu,
            course_position=1
        )
        data = {
            'course': str(self.existing_course.id),
            'course_name': self.existing_course.name,
            'course_type': CourseType.STARTER.value,
            'description': 'Updated desc',
            'course_position': 1,
            'price': 50,
        }
        request = self.create_mock_request(self.user)
        form = MenuItemForm(data=data, instance=menu_item, request=request)
        self.assertTrue(form.is_valid())
        item = form.save()
        self.assertEqual(item.course, self.existing_course)
