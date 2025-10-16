import logging, inspect, unittest
from collections import OrderedDict
from django.db import IntegrityError
from django.urls import reverse
from django.urls.exceptions import NoReverseMatch
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile

from courses.models import Course
from menus.models import Menu
from main.tests.test_base import BaseTestCase
from dinner.urls import urlpatterns

User = get_user_model()


logger = logging.getLogger(__name__)


class CreateDinnerWizardTests(BaseTestCase):
    def setUp(self):
        self.list_url = []

        for url in urlpatterns:
            self.list_url.append(url)

    @unittest.skip("CreateDinnerWizard class not yet implemented.")
    def test_get_request_login_required(self):
        logger.info(f"Testing test_get_request_login_required...")
        self.client.logout()

        for urlpattern in self.list_url:
            if hasattr(urlpattern, 'name') and urlpattern.name:  # Check if the URL pattern has a name
                if any(action in urlpattern.name for action in ['create', 'update', 'delete']):
                    url = reverse(urlpattern.name,
                                  kwargs={'pk': self.dinner.pk} if 'create' not in urlpattern.name else {}
                                  )
                    get_response = self.client.get(url)

                    # Assert that the response is Forbidden or a redirect to the login page
                    self.assertIn(get_response.status_code, [302, 403])  # redirect or forbidden
                    if get_response.status_code == 302:
                        self.assertRedirects(get_response, f"{reverse('login')}?next={url}")
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    @unittest.skip("CreateDinnerWizard class not yet implemented.")
    def test_get_request_without_pk(self):
        logger.info(f"Testing test_get_request_without_pk...")

        # fails
        self.client.login(email=self.host_login_credentials.get('email'),
                          password=self.host_login_credentials.get('password'))

        url = reverse('create-dinner-wizard')
        get_response = self.client.get(url)

        self.assertEqual(get_response.status_code, 200)
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    @unittest.skip("CreateDinnerWizard class not yet implemented.")
    def test_get_request_with_pk(self):
        # ok
        with self.assertRaises(NoReverseMatch):
            self.client.logout()
            self.client.login(email=self.host_login_credentials.get('email'), password=self.host_login_credentials.get('password'))

            response = self.client.get(reverse('create-dinner-wizard', kwargs={'pk': self.dinner.pk}))
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    @unittest.skip("CreateDinnerWizard class not yet implemented.")
    def test_post_request_slug_already_exists(self):
        # ok
        with self.assertRaises(IntegrityError):
            menu = Menu.objects.create(name="Test Menu", creator=self.host)
            course_1 = Course.objects.create(name="Test Course 1", description="This is a Test Course 1", creator=self.host)
            course_2 = Course.objects.create(name="Test Course 2", description="This is a Test Course 2", creator=self.host)
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    @unittest.skip("CreateDinnerWizard class not yet implemented.")
    def test_post_request_valid_form(self):
        # fails

        intro = {}
        menu_form = {
            'menu_form-name': 'Updated Test Menu',
            'menu_form-tags': 'New-Tag-1,New-Tag-2',
            'menu_form-pic_orig': SimpleUploadedFile(name='test_image.jpg', content=b'file_content',
                                                     content_type='image/jpeg'),
            'menu_form-x': 0,
            'menu_form-y': 0,
            'menu_form-width': 100,
            'menu_form-height': 100}

        menu_item_formset = {
            'menu_item_formset-TOTAL_FORMS': '2',
            'menu_item_formset-INITIAL_FORMS': '0',
            'menu_item_formset-MIN_NUM_FORMS': '0',
            'menu_item_formset-MAX_NUM_FORMS': '1000',
            'menu_item_formset-0-menu': self.menu,
            'menu_item_formset-0-price': 29.95,
            'menu_item_formset-1-menu': self.menu,
            'menu_item_formset-1-price': 6.25
            }

        select_dining_venue_form = {
            'select_dining_venue_form-dining_venue': self.host_venue,
            'select_dining_venue_form-seats': 5
        }

        dinner_form = {
            'dinner_form-name': 'Test Dinner 1',
            'dinner_form-description': 'This is a proforma test description. 123@#¼',
            'dinner_form-prep_time': '12',
        }

        dinner_schedule_form = {

        }

        dining_menu_formset = {
            'dining_menu_formset-TOTAL_FORMS': '1',
            'dining_menu_formset-INITIAL_FORMS': '0',
            'dining_menu_formset-name': 'Updated Test Dinner',
        }

        preview = None

        FORMS = OrderedDict([
            ("intro", intro),
            ("dining_menu_formset", dining_menu_formset),
            ("menu_form", menu_form),
            ("menu_item_formset", menu_item_formset),
            ("select_dining_venue_form", select_dining_venue_form),
            ("dinner_form", dinner_form),
            ("dinner_schedule_form", dinner_schedule_form),
            ("preview", preview),
        ])

        # Check if login is successful
        login_successful = self.client.login(email=self.host_login_credentials.get('email'),
                                             password=self.host_login_credentials.get('password'))
        self.assertTrue(login_successful, "Login failed")

        for step, (form_name, form_data) in enumerate(FORMS.items()):
            if form_name in ['intro', 'preview', 'dinner_schedule_form']:
                continue

            form_data['create_dinner_wizard-current_step'] = form_name

            # Post the form data to the view
            response = self.client.post(reverse('update-dinner-wizard', kwargs={'pk': self.dinner.pk}), data=form_data)

        # Assert the response status and content
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Wizard Complete")
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    @unittest.skip("CreateDinnerWizard class not yet implemented.")
    def test_post_request_invalid_form(self):
        # fails
        self.client.login(email=self.host_login_credentials.get('email'),
                          password=self.host_login_credentials.get('password'))

        form_data = {
            'name': '',
        }

        url = reverse('update-dinner-wizard', kwargs={'pk': self.dinner.pk})

        # Fetching the response
        response = self.client.post(url, data=form_data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This field is required.")
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    @unittest.skip("CreateDinnerWizard class not yet implemented.")
    def test_permission_denied_for_non_owner(self):
        # ok
        self.client.login(email=self.fake_user_login_credentials.get('email'),
                          password=self.fake_user_login_credentials.get('password'))

        get_response = self.client.get(reverse('update-dinner-wizard', kwargs={'pk': self.dinner.pk}))
        post_response = self.client.post(reverse('update-dinner-wizard', kwargs={'pk': self.dinner.pk}))

        self.assertEqual(get_response.status_code, 403)
        self.assertEqual(post_response.status_code, 403)
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    @unittest.skip("CreateDinnerWizard class not yet implemented.")
    def test_permission_allowed_for_admin(self):
        # fails
        self.client.logout()
        self.client.login(email=self.admin_user_login_credentials.get('email'),
                          password=self.admin_user_login_credentials.get('password'))

        url = reverse('update-dinner-wizard', kwargs={'pk': self.dinner.pk})

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")
