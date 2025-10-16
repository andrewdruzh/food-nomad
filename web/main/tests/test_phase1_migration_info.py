"""
Migration info for test_phase1.py

This file contained comprehensive tests that have been reorganized for better structure.
The tests have been moved to their appropriate app directories:

1. Model tests:
   - Menu, MenuItem, MenuPicture models → menus/tests/test_models.py
   - Course, CoursePicture models → courses/tests/test_models.py

2. Form tests:
   - MenuItemForm → menus/tests/test_forms.py

3. URL tests:
   - Menu URLs → menus/tests/test_urls.py

4. View tests:
   - Menu create/update views → menus/tests/test_views.py

5. Manager tests:
   - CompositeFormSetManager → main/tests/test_composite_formset_manager.py

6. Image editing tests:
   - ImageEditing mixin → main/tests/test_image_editing.py

Each test class is now located in the most appropriate app and follows Django's 
recommended testing structure.

To run specific test categories:
- python manage.py test menus.tests.test_models
- python manage.py test menus.tests.test_forms
- python manage.py test menus.tests.test_urls
- python manage.py test menus.tests.test_views
- python manage.py test courses.tests.test_models
- python manage.py test main.tests.test_composite_formset_manager
- python manage.py test main.tests.test_image_editing

"""
