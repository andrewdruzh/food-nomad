from django.test import TestCase
from django.test import override_settings
from django.urls import reverse, resolve

from menus import views

import uuid


@override_settings(LANGUAGE_CODE='en', LANGUAGES=[('en', 'English')])
class TestMenusUrls(TestCase):

    def test_urls_resolve_to_correct_views(self):
        self.assertEqual(resolve(reverse('list-menus')).func, views.list_menus)
        self.assertEqual(resolve(reverse('create-menu')).func, views.create_menu_with_courses)
        self.assertEqual(resolve(reverse('update-menu', kwargs={'pk': uuid.uuid4()})).func, views.update_menu_with_courses)
        self.assertEqual(resolve(reverse('delete-menu', kwargs={'pk': uuid.uuid4()})).func, views.delete_menu)
        self.assertEqual(resolve(reverse('create-menu-old')).func, views.create_menu_with_courses_old)

    def test_reverse_urls(self):
        pk = uuid.uuid4()
        self.assertTrue(reverse('list-menus').endswith('/menus/'))
        self.assertTrue(reverse('create-menu').endswith('/menus/create/'))
        self.assertTrue(reverse('update-menu', kwargs={'pk': pk}).endswith(f'/menus/update/{pk}/'))
        self.assertTrue(reverse('delete-menu', kwargs={'pk': pk}).endswith(f'/menus/delete/{pk}/'))

    def test_get_requests_status_codes(self):
        pk = uuid.uuid4()

        urls = [
            reverse('list-menus'),
            reverse('create-menu'),
            reverse('update-menu', kwargs={'pk': pk}),
            reverse('delete-menu', kwargs={'pk': pk}),
        ]

        for url in urls:
            response = self.client.get(url)
            self.assertIn(response.status_code, [200, 302, 404])
