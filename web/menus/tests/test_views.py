from django.test import TestCase
from django.test import override_settings
from django.contrib.auth import get_user_model
from django.urls import reverse

from menus.models import Menu, MenuItem
from courses.models import Course

import json

User = get_user_model()


@override_settings(LANGUAGE_CODE='en', LANGUAGES=[('en', 'English')])
class MenusCreateUpdateViewsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='viewstester@example.com',
            first_name='Views',
            last_name='Tester',
            password='pass'
        )
        self.client.force_login(self.user)

    def test_create_menu_with_courses_get(self):
        url = reverse('create-menu')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

    def test_create_menu_with_courses_post_minimal_valid(self):
        url = reverse('create-menu')
        data = {
            'name': 'Views Test Menu',
            'description': 'desc',
            'language': 'en',
            # menu_pictures formset management
            'menu_pictures-TOTAL_FORMS': '0',
            'menu_pictures-INITIAL_FORMS': '0',
            'menu_pictures-MIN_NUM_FORMS': '0',
            'menu_pictures-MAX_NUM_FORMS': '5',
            # menu_items formset management
            'menu_items-TOTAL_FORMS': '0',
            'menu_items-INITIAL_FORMS': '0',
            'menu_items-MIN_NUM_FORMS': '0',
            'menu_items-MAX_NUM_FORMS': '13',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 204)
        self.assertTrue(Menu.objects.filter(name='Views Test Menu', creator=self.user).exists())

        # Check hx-trigger header
        self.assertIn('hx-trigger', response.headers)
        trigger_data = json.loads(response.headers['hx-trigger'])
        self.assertIn('courseChanged', trigger_data)
        self.assertIn('showMessage', trigger_data)

    def test_update_menu_with_courses_get(self):
        menu = Menu.objects.create(name='To Update', creator=self.user)
        url = reverse('update-menu', kwargs={'pk': menu.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

    def test_update_menu_with_courses_post_minimal_valid(self):
        menu = Menu.objects.create(name='To Update 2', creator=self.user)
        url = reverse('update-menu', kwargs={'pk': menu.id})
        data = {
            'name': menu.name,
            'description': 'new description',
            'language': 'en',
            # menu_pictures formset management
            'menu_pictures-TOTAL_FORMS': '0',
            'menu_pictures-INITIAL_FORMS': '0',
            'menu_pictures-MIN_NUM_FORMS': '0',
            'menu_pictures-MAX_NUM_FORMS': '5',
            # menu_items formset management
            'menu_items-TOTAL_FORMS': '0',
            'menu_items-INITIAL_FORMS': '0',
            'menu_items-MIN_NUM_FORMS': '0',
            'menu_items-MAX_NUM_FORMS': '13',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 204)
        menu.refresh_from_db()
        self.assertEqual(menu.description, 'new description')

        # Check hx-trigger header
        self.assertIn('hx-trigger', response.headers)
        trigger_data = json.loads(response.headers['hx-trigger'])
        self.assertIn('courseChanged', trigger_data)
        self.assertIn('showMessage', trigger_data)

    # -------- Negative cases --------
    def test_create_menu_requires_login_get(self):
        self.client.logout()
        url = reverse('create-menu')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)

    def test_create_menu_requires_login_post(self):
        self.client.logout()
        url = reverse('create-menu')
        data = {
            'name': 'Should Not Create',
            'description': 'desc',
            'language': 'en',
            'menu_pictures-TOTAL_FORMS': '0',
            'menu_pictures-INITIAL_FORMS': '0',
            'menu_pictures-MIN_NUM_FORMS': '0',
            'menu_pictures-MAX_NUM_FORMS': '5',
            'menu_items-TOTAL_FORMS': '0',
            'menu_items-INITIAL_FORMS': '0',
            'menu_items-MIN_NUM_FORMS': '0',
            'menu_items-MAX_NUM_FORMS': '13',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)

    def test_create_menu_post_invalid_missing_management(self):
        url = reverse('create-menu')
        data = {
            'name': 'Invalid Menu',
            'description': 'desc',
            'language': 'en',
            # Intentionally omit child formset management fields
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Menu.objects.filter(name='Invalid Menu', creator=self.user).exists())

    def test_update_menu_requires_login_get(self):
        menu = Menu.objects.create(name='Upd Login GET', creator=self.user)
        self.client.logout()
        url = reverse('update-menu', kwargs={'pk': menu.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)

    def test_update_menu_requires_login_post(self):
        menu = Menu.objects.create(name='Upd Login POST', creator=self.user)
        self.client.logout()
        url = reverse('update-menu', kwargs={'pk': menu.id})
        data = {
            'name': menu.name,
            'description': 'attempt',
            'language': 'en',
            'menu_pictures-TOTAL_FORMS': '0',
            'menu_pictures-INITIAL_FORMS': '0',
            'menu_pictures-MIN_NUM_FORMS': '0',
            'menu_pictures-MAX_NUM_FORMS': '5',
            'menu_items-TOTAL_FORMS': '0',
            'menu_items-INITIAL_FORMS': '0',
            'menu_items-MIN_NUM_FORMS': '0',
            'menu_items-MAX_NUM_FORMS': '13',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)

    def test_update_menu_post_invalid_missing_management(self):
        menu = Menu.objects.create(name='Upd Invalid', description='orig desc', creator=self.user)
        url = reverse('update-menu', kwargs={'pk': menu.id})
        data = {
            'name': menu.name,
            'description': 'try change',
            'language': 'en',
            # Intentionally omit child formset management fields
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 200)
        menu.refresh_from_db()
        self.assertEqual(menu.description, 'orig desc')

    # -------- Through-model scenarios --------
    def test_create_menu_with_existing_course_update_flag(self):
        """Existing course + update_course flag should update Course fields."""
        existing_course = Course.objects.create(
            name='Original Course',
            creator=self.user,
            description='orig desc',
            price=10
        )
        
        url = reverse('create-menu')
        data = {
            'name': 'Menu Update Course',
            'description': 'desc',
            'language': 'en',
            # menu_pictures management
            'menu_pictures-TOTAL_FORMS': '0',
            'menu_pictures-INITIAL_FORMS': '0',
            'menu_pictures-MIN_NUM_FORMS': '0',
            'menu_pictures-MAX_NUM_FORMS': '5',
            # menu_items management + one item
            'menu_items-TOTAL_FORMS': '1',
            'menu_items-INITIAL_FORMS': '0',
            'menu_items-MIN_NUM_FORMS': '0',
            'menu_items-MAX_NUM_FORMS': '13',
            # Menu item 0: existing course with update flag
            'menu_items-0-id': '',
            'menu_items-0-course': str(existing_course.id),
            'menu_items-0-course_name': 'Updated Course Name',
            'menu_items-0-course_description': 'Updated course desc',
            'menu_items-0-course_price': '25',
            'menu_items-0-course_type': MenuItem.CourseType.MAIN,
            'menu_items-0-description': 'Updated course desc',
            'menu_items-0-price': '25',
            'menu_items-0-ORDER': '1',
            'menu_items-0-update_course': 'on',
            # nested course_pictures management (required by validator)
            'menu_items-0-course_pictures-TOTAL_FORMS': '0',
            'menu_items-0-course_pictures-INITIAL_FORMS': '0',
            'menu_items-0-course_pictures-MIN_NUM_FORMS': '0',
            'menu_items-0-course_pictures-MAX_NUM_FORMS': '5',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 204)
        
        # Check course was updated
        existing_course.refresh_from_db()
        self.assertEqual(existing_course.name, 'Updated Course Name')
        self.assertEqual(existing_course.description, 'Updated course desc')
        self.assertEqual(existing_course.price, 25)
        
        # Check menu item was created
        menu = Menu.objects.get(name='Menu Update Course')
        menu_item = MenuItem.objects.get(menu=menu)
        self.assertEqual(menu_item.course, existing_course)

    def test_create_menu_with_existing_course_no_update_flag(self):
        """Existing course without update flag should keep Course unchanged."""
        existing_course = Course.objects.create(
            name='Keep Original',
            creator=self.user,
            description='keep desc',
            price=15
        )
        
        url = reverse('create-menu')
        data = {
            'name': 'Menu Keep Course',
            'description': 'desc',
            'language': 'en',
            'menu_pictures-TOTAL_FORMS': '0',
            'menu_pictures-INITIAL_FORMS': '0',
            'menu_pictures-MIN_NUM_FORMS': '0',
            'menu_pictures-MAX_NUM_FORMS': '5',
            'menu_items-TOTAL_FORMS': '1',
            'menu_items-INITIAL_FORMS': '0',
            'menu_items-MIN_NUM_FORMS': '0',
            'menu_items-MAX_NUM_FORMS': '13',
            'menu_items-0-id': '',
            'menu_items-0-course': str(existing_course.id),
            'menu_items-0-course_name': 'Try Change Name',
            'menu_items-0-course_type': MenuItem.CourseType.STARTER,
            'menu_items-0-description': 'Try change desc',
            'menu_items-0-price': '99',
            'menu_items-0-ORDER': '1',
            # No update_course flag
            'menu_items-0-course_pictures-TOTAL_FORMS': '0',
            'menu_items-0-course_pictures-INITIAL_FORMS': '0',
            'menu_items-0-course_pictures-MIN_NUM_FORMS': '0',
            'menu_items-0-course_pictures-MAX_NUM_FORMS': '5',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 204)
        
        # Check course remains unchanged
        existing_course.refresh_from_db()
        self.assertEqual(existing_course.name, 'Keep Original')
        self.assertEqual(existing_course.description, 'keep desc')
        self.assertEqual(existing_course.price, 15)
        
        # Check menu item was created with existing course
        menu = Menu.objects.get(name='Menu Keep Course')
        menu_item = MenuItem.objects.get(menu=menu)
        self.assertEqual(menu_item.course, existing_course)

    def test_create_menu_with_new_course_creation(self):
        """No course selected + course_name should create new Course."""
        url = reverse('create-menu')
        data = {
            'name': 'Menu Create Course',
            'description': 'desc',
            'language': 'en',
            'menu_pictures-TOTAL_FORMS': '0',
            'menu_pictures-INITIAL_FORMS': '0',
            'menu_pictures-MIN_NUM_FORMS': '0',
            'menu_pictures-MAX_NUM_FORMS': '5',
            'menu_items-TOTAL_FORMS': '1',
            'menu_items-INITIAL_FORMS': '0',
            'menu_items-MIN_NUM_FORMS': '0',
            'menu_items-MAX_NUM_FORMS': '13',
            'menu_items-0-id': '',
            'menu_items-0-course': '',  # No existing course
            'menu_items-0-course_name': 'Brand New Course',  # creation_field
            'menu_items-0-course_description': 'New course desc',
            'menu_items-0-course_price': '12',
            'menu_items-0-course_type': MenuItem.CourseType.DESSERT,
            'menu_items-0-description': 'New course desc',  # menu item
            'menu_items-0-price': '12',  # menu item
            'menu_items-0-ORDER': '1',
            'menu_items-0-course_pictures-TOTAL_FORMS': '0',
            'menu_items-0-course_pictures-INITIAL_FORMS': '0',
            'menu_items-0-course_pictures-MIN_NUM_FORMS': '0',
            'menu_items-0-course_pictures-MAX_NUM_FORMS': '5',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 204)
        
        # Check new course was created
        new_course = Course.objects.get(name='Brand New Course')
        self.assertEqual(new_course.creator, self.user)
        self.assertEqual(new_course.description, 'New course desc')
        self.assertEqual(new_course.price, 12)
        
        # Check menu item links to new course
        menu = Menu.objects.get(name='Menu Create Course')
        menu_item = MenuItem.objects.get(menu=menu)
        self.assertEqual(menu_item.course, new_course)

    def test_update_menu_with_course_scenarios(self):
        """Test update view also handles through-model scenarios correctly."""
        existing_course = Course.objects.create(
            name='Update Test Course',
            creator=self.user,
            description='update test',
            price=20
        )
        menu = Menu.objects.create(name='Update Test Menu', creator=self.user)
        
        url = reverse('update-menu', kwargs={'pk': menu.id})
        data = {
            'name': menu.name,
            'description': 'updated menu desc',
            'language': 'en',
            'menu_pictures-TOTAL_FORMS': '0',
            'menu_pictures-INITIAL_FORMS': '0',
            'menu_pictures-MIN_NUM_FORMS': '0',
            'menu_pictures-MAX_NUM_FORMS': '5',
            'menu_items-TOTAL_FORMS': '1',
            'menu_items-INITIAL_FORMS': '0',
            'menu_items-MIN_NUM_FORMS': '0',
            'menu_items-MAX_NUM_FORMS': '13',
            'menu_items-0-id': '',
            'menu_items-0-course': '',
            'menu_items-0-course_name': 'Update View New Course',
            'menu_items-0-course_description': 'new via update',
            'menu_items-0-course_price': '30',
            'menu_items-0-course_type': MenuItem.CourseType.MAIN,
            'menu_items-0-description': 'new via update',
            'menu_items-0-price': '30',
            'menu_items-0-ORDER': '1',
            'menu_items-0-course_pictures-TOTAL_FORMS': '0',
            'menu_items-0-course_pictures-INITIAL_FORMS': '0',
            'menu_items-0-course_pictures-MIN_NUM_FORMS': '0',
            'menu_items-0-course_pictures-MAX_NUM_FORMS': '5',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 204)
        
        # Check hx-trigger
        self.assertIn('hx-trigger', response.headers)
        
        # Check new course created via update view
        new_course = Course.objects.get(name='Update View New Course')
        self.assertEqual(new_course.creator, self.user)
        
        # Check menu item created
        menu_item = MenuItem.objects.get(menu=menu)
        self.assertEqual(menu_item.course, new_course)
