import logging
from django.contrib.auth.models import User, AnonymousUser
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError, ObjectDoesNotExist
from django.forms import modelformset_factory
from django.test import RequestFactory, TestCase
from django.urls import reverse
from rating_system.models import Review, AverageRating
from unittest.mock import patch
from main.tests.test_base import BaseTestCase

from rating_system.forms import ReviewForm, NumericRatingForm, BaseNumericRatingFormSet
from rating_system.models import ReviewAttribute, NumericRating

logger = logging.getLogger(__name__)


class ReviewFormTests(BaseTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

    def setUp(self):
        self.factory = RequestFactory()
        self.reviewer = self.guest

    def test_clean_without_request_raises(self):
        form = ReviewForm(data={})
        with self.assertRaises(ValidationError):
            form.clean()

    def test_clean_anonymous_user_raises(self):
        request = self.factory.get('/')
        request.user = AnonymousUser()
        form = ReviewForm(data={}, request=request)
        with self.assertRaises(ValidationError):
            form.clean()

    def test_save_sets_user(self):
        request = self.factory.post('/')
        request.user = self.reviewer
        ct = ContentType.objects.get_for_model(self.reviewer)
        form = ReviewForm(
            data={'content_type': ct.id, 'object_id': self.reviewer.id},
            request=request
        )
        self.assertTrue(form.is_valid())
        review = form.save()
        self.assertEqual(review.reviewer, self.reviewer)

class NumericRatingFormSetTests(BaseTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

    def setUp(self):
        self.attr = ReviewAttribute.objects.create(
            name="Test Rating", is_textual=False,
            content_type=ContentType.objects.get_for_model(User)
        )
        FormSet = modelformset_factory(
            NumericRating,
            form=NumericRatingForm,
            formset=BaseNumericRatingFormSet,
            extra=1,
            can_delete=False
        )
        self.FormSet = FormSet

    def test_missing_review_rating_adds_error(self):
        data = {
            'form-TOTAL_FORMS': '1',
            'form-INITIAL_FORMS': '0',
            'form-MIN_NUM_FORMS': '0',
            'form-MAX_NUM_FORMS': '1000',
            'form-0-attribute': str(self.attr.id),
            'form-0-review_rating': ''
        }
        formset = self.FormSet(data=data, queryset=NumericRating.objects.none())
        self.assertFalse(formset.is_valid())
        self.assertIn('This field is required.', formset.forms[0].errors['review_rating'])


class CreateReviewViewTests(BaseTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

    def setUp(self):
        super().setUp()

        self.url = reverse('create-review')

        # for POST tests
        self.content_type_user = ContentType.objects.get_for_model(self.host)
        self.content_type_other = ContentType.objects.get_for_model(self.guest)
        self.user_obj = self.host
        self.other_obj = self.guest

    def test_create_review_get(self):
        """
        tests the 'get' request of the create_review view.

        url = create_review view
        """

        class_name = self.reservation_past_1.__class__.__name__
        app_label = self.reservation_past_1._meta.app_label

        response = self.client.get(self.url, {
            'content_types': f'{self.dinner.__class__.__name__},{self.guest.__class__.__name__}',
            'object_ids': f'{self.dinner.id},{self.guest.id}',
            'role': 'guest',  # reviewers role -> 'host' or 'guest'
            'reviewed_content_type': f"{class_name} | {app_label}",  # i.e. reservation
            'reviewed_object_id': self.reservation_past_1.id
        })

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'rating_system/review_form.html')

    def test_create_review_get_invalid_content_type(self):
        """
        tests the 'get' request of the create_review view with a wrong content_type.

        url = create_review view
        """
        try:
            with self.assertRaises(ObjectDoesNotExist):
                self.client.get(self.url, {
                        'content_types': 'invalid_content_type',
                        'object_ids': f'{self.dinner.id}',
                        'role': 'guest',
                        'reviewed_content_type': 'invalid_content_type',
                        'reviewed_object_id': self.dinner.id
                })

        except ObjectDoesNotExist as err:
            logging.info(f"[SUCCESS] ObjectDoesNotExist Exception raised {err}")
        else:
            self.fail("Expected ObjectDoesNotExist was not raised")

    def test_create_review_get_mismatched_content_types_and_ids(self):
        """
        tests the 'get' request of the create_review view with mismatching content_types and object ids.

        url = create_review view
        """
        class_name = self.reservation_past_1.__class__.__name__
        app_label = self.reservation_past_1._meta.app_label

        response = self.client.get(self.url, {
            'content_types': self.dinner.__class__.__name__,
            'object_ids': f'{self.dinner.id},{self.host.id}',
            'role': 'test_role',
            'reviewed_content_type': f"{class_name} | {app_label}",
            'reviewed_object_id': self.reservation_past_1.id
        })
        self.assertRaises(ValidationError)  # todo: assert the right validation error is caught

    def test_create_review_post(self):
        """
        tests the 'post' request of the create_review view.

        url = create_review view
        """
        with patch('path.to.get_review_formsets') as mock_get_formsets, \
                patch('path.to.get_client_ip') as mock_get_client_ip:
            mock_get_formsets.return_value = ([], {}, {})
            mock_get_client_ip.return_value = ('127.0.0.1', True)

            response = self.client.post(self.url, {
                'content_types': f'{self.content_type_user.model},{self.content_type_other.model}',
                'object_ids': f'{self.user_obj.id},{self.other_obj.id}',
                'role': 'test_role',
                'reviewed_content_type': self.content_type_user.model,
                'reviewed_object_id': self.user_obj.id
            })
            self.assertEqual(response.status_code, 302)  # Redirect after successful form submission
            self.assertTrue(Review.objects.exists())

    def test_create_review_post_invalid_data(self):
        """
        tests the 'post' request of the create_review view with a invalid data.

        url = create_review view
        """
        response = self.client.post(self.url, {
            'content_types': f'{self.content_type_user.model},{self.content_type_other.model}',
            'object_ids': f'{self.user_obj.id},{self.other_obj.id}',
            'role': '',
            'reviewed_content_type': self.content_type_user.model,
            'reviewed_object_id': self.user_obj.id
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("The role parameter must be present if 'user' content type is included.", response.content.decode())
