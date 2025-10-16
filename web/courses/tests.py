import logging
import inspect
from django.contrib.auth import get_user_model
from django.urls import reverse, NoReverseMatch
from courses.models import Course
from courses.forms import CourseForm
from django.utils.translation import override
from main.tests.test_base import BaseTestCase

# Import new tests
from .tests.test_models import CourseModelsTest

logger = logging.getLogger(__name__)
User = get_user_model()


class CourseModelTests(BaseTestCase):

    def test_create_course_sets_slug(self):
        logger.debug("Creating course and checking slug generation")
        course = Course.objects.create(name='Test Dish', creator=self.host)
        self.assertEqual(course.slug, 'test-dish')
        self.assertEqual(str(course), 'Test Dish')
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    def test_duplicate_course_name_same_creator_raises(self):
        logger.debug("Testing unique constraint: same creator cannot reuse course name")
        Course.objects.create(name='Unique Dish', creator=self.host)
        with self.assertRaises(Exception):
            Course.objects.create(name='Unique Dish', creator=self.host)
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    def test_duplicate_public_name_raises(self):
        logger.debug("Testing unique constraint: public course name must be unique")
        Course.objects.create(name='Public Dish', creator=self.host, public=True)
        with self.assertRaises(Exception):
            Course.objects.create(name='Public Dish', creator=self.host, public=True)
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")


class CourseFormTests(BaseTestCase):

    def test_course_form_valid(self):
        logger.debug("Testing valid CourseForm input")
        form_data = {
            'name': 'Form Dish',
            'type': '',
            'description': 'Delicious',
            'price': 15,
            'creator': self.host.id,
        }
        form = CourseForm(data=form_data)
        self.assertTrue(form.is_valid(), msg=form.errors)
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    def test_course_form_invalid_missing_creator(self):
        logger.debug("Testing saving course_form to DB with missing creator id")
        # creator is required, so omitting it should error
        form_data = {
            'name': 'Missing Creator',
            'type': '',
            'description': 'No creator set',
            'price': 10,
        }
        form = CourseForm(data=form_data)
        self.assertTrue(form.is_valid())

        with self.assertRaises(ValueError):
            form.save()  # should raise because creator is not set
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")


class CourseViewTests(BaseTestCase):
    @override('en')
    def test_list_courses_view(self):
        logger.debug("Testing list courses view")
        self.client.login(**self.host_login_credentials)
        response = self.client.get(reverse('list-courses'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.course_1.name)
        self.assertContains(response, self.course_2.name)
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    @override('en')
    def test_course_detail_view(self):
        logger.debug("Testing courses detail view")

        url = reverse('course-detail', args=[self.course_1.slug, str(self.course_1.id)])
        try:
            response = self.client.get(url)

            if response.status_code == 404:
                logger.error(
                    f"404 Not Found: {url} "
                    f"=> {inspect.currentframe().f_code.co_name} "
                    f"args: slug={self.course_1.slug} id={self.course_1.id}"
                )
                self.fail(f"URL {url} returned 404 (Not Found)")
        except NoReverseMatch as err:
            logger.error(f"NoReverseMatch => {inspect.currentframe().f_code.co_name}: {err}\n")
            self.fail(f"NoReverseMatch: {err}")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.course_1.description)
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    @override('en')
    def test_create_course_view(self):
        logger.debug("Testing course creation view")
        self.client.login(**self.host_login_credentials)
        data = {
            'name': 'Created Course',
            'type': '',
            'description': 'Created in test',
            'price': 25,
        }
        url = reverse('create-course')
        response = self.client.post(url, data)
        if response.status_code == 404:
            logger.error(
                f"404 Not Found: {url} "
                f"=> {inspect.currentframe().f_code.co_name} "
                f"args: slug={self.course_1.slug} id={self.course_1.id}"
            )
            self.fail(f"URL {url} returned 404 (Not Found)")

        self.assertEqual(response.status_code, 204)
        self.assertTrue(Course.objects.filter(name='Created Course').exists())
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    @override('en')
    def test_update_course_view(self):
        logger.debug("Testing course update view")
        self.client.login(**self.host_login_credentials)
        data = {
            'name': 'Updated Course',
            'type': '',
            'description': 'Updated desc',
            'price': 50,
        }
        url = reverse('update-course', args=[self.course_1.id])
        response = self.client.post(url, data)
        if response.status_code == 404:
            logger.error(
                f"404 Not Found: {url} "
                f"=> {inspect.currentframe().f_code.co_name} "
                f"args: slug={self.course_1.slug} id={self.course_1.id}"
            )
            self.fail(f"URL {url} returned 404 (Not Found)")

        self.assertEqual(response.status_code, 204)
        self.course_1.refresh_from_db()
        self.assertEqual(self.course_1.name, 'Updated Course')
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    @override('en')
    def test_delete_course_view(self):
        logger.debug("Testing course delete view")
        self.client.login(**self.host_login_credentials)
        url = reverse('delete-course', args=[self.course_2.id])
        response = self.client.delete(url)
        if response.status_code == 404:
            logger.error(
                f"404 Not Found: {url} "
                f"=> {inspect.currentframe().f_code.co_name} "
                f"args: slug={self.course_2.slug} id={self.course_2.id}"
            )
            self.fail(f"URL {url} returned 404 (Not Found)")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Course.objects.filter(id=self.course_2.id).exists())
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")
