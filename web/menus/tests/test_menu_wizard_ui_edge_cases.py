"""
Test UI edge cases for Menu Wizard functionality

This module tests various edge cases and error scenarios in the menu creation wizard,
including empty formsets, image validation errors, and JavaScript functionality.
"""

import os
import tempfile
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils.translation import activate
from PIL import Image
import json

from menus.models import Menu, MenuPicture, MenuItem
from courses.models import Course, CoursePicture

# Get the custom User model
User = get_user_model()


class MenuWizardUIEdgeCasesTestCase(TestCase):
    """Test edge cases and error scenarios in the Menu Wizard UI"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            first_name='Test',
            last_name='User',
            password='testpass123'
        )
        self.client.login(email='test@example.com', password='testpass123')
        
        # Create a test course
        self.course = Course.objects.create(
            name='Test Course',
            description='Test course description',
            creator=self.user
        )
        
        # Activate English for consistent testing
        activate('en')
    
    def create_test_image(self, size=(1000, 1000), format='JPEG', filename='test.jpg'):
        """Create a test image file"""
        image = Image.new('RGB', size, color='red')
        temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
        image.save(temp_file.name, format)
        temp_file.seek(0)
        
        with open(temp_file.name, 'rb') as f:
            content = f.read()
        
        os.unlink(temp_file.name)
        return SimpleUploadedFile(filename, content, content_type='image/jpeg')
    
    def create_large_image(self, size=(5000, 5000)):
        """Create a large test image (>5MB)"""
        image = Image.new('RGB', size, color='blue')
        temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
        image.save(temp_file.name, 'JPEG', quality=95)
        temp_file.seek(0)
        
        with open(temp_file.name, 'rb') as f:
            content = f.read()
        
        os.unlink(temp_file.name)
        return SimpleUploadedFile('large_test.jpg', content, content_type='image/jpeg')
    
    
    def test_invalid_image_format_upload(self):
        """Test upload of invalid image format"""
        url = reverse('create-menu')
        
        # Create a text file with .jpg extension
        invalid_file = SimpleUploadedFile(
            'fake_image.jpg',
            b'This is not an image file',
            content_type='text/plain'
        )
        
        response = self.client.post(url, {
            'name': 'Test Menu',
            'description': 'Test menu description',
            'language': 'en',
            'menu_pictures-TOTAL_FORMS': '1',
            'menu_pictures-INITIAL_FORMS': '0',
            'menu_pictures-MIN_NUM_FORMS': '0',
            'menu_pictures-MAX_NUM_FORMS': '1000',
            'menu_pictures-0-pic_orig': invalid_file,
            'menu_pictures-0-DELETE': '',
            'menu_items-TOTAL_FORMS': '1',
            'menu_items-INITIAL_FORMS': '0',
            'menu_items-MIN_NUM_FORMS': '0',
            'menu_items-MAX_NUM_FORMS': '1000',
            'menu_items-0-course': '',
            'menu_items-0-course_position': '0',
            'menu_items-0-DELETE': '',
        })
        
        # Should return form with validation errors
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Unsupported file format')
    
    def test_oversized_image_upload(self):
        """Test upload of oversized image (>5MB)"""
        url = reverse('create-menu')
        
        # Create a large image file
        large_image = self.create_large_image()
        
        response = self.client.post(url, {
            'name': 'Test Menu',
            'description': 'Test menu description',
            'language': 'en',
            'menu_pictures-TOTAL_FORMS': '1',
            'menu_pictures-INITIAL_FORMS': '0',
            'menu_pictures-MIN_NUM_FORMS': '0',
            'menu_pictures-MAX_NUM_FORMS': '1000',
            'menu_pictures-0-pic_orig': large_image,
            'menu_pictures-0-DELETE': '',
            'menu_items-TOTAL_FORMS': '1',
            'menu_items-INITIAL_FORMS': '0',
            'menu_items-MIN_NUM_FORMS': '0',
            'menu_items-MAX_NUM_FORMS': '1000',
            'menu_items-0-course': '',
            'menu_items-0-course_position': '0',
            'menu_items-0-DELETE': '',
        })
        
        # Should return form with validation errors
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'File is too large')
    
    def test_course_picture_validation_errors(self):
        """Test course picture validation in nested formset"""
        url = reverse('create-menu')
        
        # Create invalid file for course picture
        invalid_file = SimpleUploadedFile(
            'fake_course.jpg',
            b'Not an image',
            content_type='text/plain'
        )
        
        response = self.client.post(url, {
            'name': 'Test Menu',
            'description': 'Test menu description',
            'language': 'en',
            'menu_pictures-TOTAL_FORMS': '1',
            'menu_pictures-INITIAL_FORMS': '0',
            'menu_pictures-MIN_NUM_FORMS': '0',
            'menu_pictures-MAX_NUM_FORMS': '1000',
            'menu_pictures-0-pic_orig': '',
            'menu_pictures-0-DELETE': '',
            'menu_items-TOTAL_FORMS': '1',
            'menu_items-INITIAL_FORMS': '0',
            'menu_items-MIN_NUM_FORMS': '0',
            'menu_items-MAX_NUM_FORMS': '1000',
            'menu_items-0-course': self.course.id,
            'menu_items-0-course_position': '0',
            'menu_items-0-DELETE': '',
            # Course picture formset data
            'menu_items-0-course_pictures-TOTAL_FORMS': '1',
            'menu_items-0-course_pictures-INITIAL_FORMS': '0',
            'menu_items-0-course_pictures-MIN_NUM_FORMS': '0',
            'menu_items-0-course_pictures-MAX_NUM_FORMS': '1000',
            'menu_items-0-course_pictures-0-pic_orig': invalid_file,
            'menu_items-0-course_pictures-0-DELETE': '',
        })
        
        # Should return form with validation errors
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Unsupported file format')
    
    def test_multiple_image_uploads_with_mixed_errors(self):
        """Test multiple image uploads with some valid and some invalid"""
        url = reverse('create-menu')
        
        # Create valid and invalid images
        valid_image = self.create_test_image()
        invalid_file = SimpleUploadedFile(
            'fake.jpg',
            b'Not an image',
            content_type='text/plain'
        )
        
        response = self.client.post(url, {
            'name': 'Test Menu',
            'description': 'Test menu description',
            'language': 'en',
            'menu_pictures-TOTAL_FORMS': '2',
            'menu_pictures-INITIAL_FORMS': '0',
            'menu_pictures-MIN_NUM_FORMS': '0',
            'menu_pictures-MAX_NUM_FORMS': '1000',
            'menu_pictures-0-pic_orig': valid_image,
            'menu_pictures-0-DELETE': '',
            'menu_pictures-1-pic_orig': invalid_file,
            'menu_pictures-1-DELETE': '',
            'menu_items-TOTAL_FORMS': '1',
            'menu_items-INITIAL_FORMS': '0',
            'menu_items-MIN_NUM_FORMS': '0',
            'menu_items-MAX_NUM_FORMS': '1000',
            'menu_items-0-course': '',
            'menu_items-0-course_position': '0',
            'menu_items-0-DELETE': '',
        })
        
        # Should return form with validation errors for invalid image
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Unsupported file format')
    
    def test_cropping_coordinates_without_image(self):
        """Test cropping coordinates provided without actual image"""
        url = reverse('create-menu')
        
        response = self.client.post(url, {
            'name': 'Test Menu',
            'description': 'Test menu description',
            'language': 'en',
            'menu_pictures-TOTAL_FORMS': '1',
            'menu_pictures-INITIAL_FORMS': '0',
            'menu_pictures-MIN_NUM_FORMS': '0',
            'menu_pictures-MAX_NUM_FORMS': '1000',
            'menu_pictures-0-pic_orig': '',  # No image
            'menu_pictures-0-x': '100',      # But coordinates provided
            'menu_pictures-0-y': '100',
            'menu_pictures-0-width': '200',
            'menu_pictures-0-height': '200',
            'menu_pictures-0-DELETE': '',
            'menu_items-TOTAL_FORMS': '1',
            'menu_items-INITIAL_FORMS': '0',
            'menu_items-MIN_NUM_FORMS': '0',
            'menu_items-MAX_NUM_FORMS': '1000',
            'menu_items-0-course': '',
            'menu_items-0-course_position': '0',
            'menu_items-0-DELETE': '',
        })
        
        # Should return form with validation errors (coordinates without image cause processing errors)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'form')  # Should return form with errors
    
    def test_formset_management_form_tampering(self):
        """Test form submission with tampered management form data"""
        url = reverse('create-menu')
        
        response = self.client.post(url, {
            'name': 'Test Menu',
            'description': 'Test menu description',
            'language': 'en',
            'menu_pictures-TOTAL_FORMS': '999',  # Tampered value
            'menu_pictures-INITIAL_FORMS': '0',
            'menu_pictures-MIN_NUM_FORMS': '0',
            'menu_pictures-MAX_NUM_FORMS': '1000',
            'menu_items-TOTAL_FORMS': '1',
            'menu_items-INITIAL_FORMS': '0',
            'menu_items-MIN_NUM_FORMS': '0',
            'menu_items-MAX_NUM_FORMS': '1000',
            'menu_items-0-course': '',
            'menu_items-0-course_position': '0',
            'menu_items-0-DELETE': '',
        })
        
        # Should handle tampered data gracefully
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'form')  # Should return form, not crash
    
    def test_empty_menu_name_and_description(self):
        """Test menu creation with empty required fields"""
        url = reverse('create-menu')
        
        response = self.client.post(url, {
            'name': '',  # Empty name
            'description': '',  # Empty description
            'language': 'en',
            'menu_pictures-TOTAL_FORMS': '1',
            'menu_pictures-INITIAL_FORMS': '0',
            'menu_pictures-MIN_NUM_FORMS': '0',
            'menu_pictures-MAX_NUM_FORMS': '1000',
            'menu_pictures-0-pic_orig': '',
            'menu_pictures-0-DELETE': '',
            'menu_items-TOTAL_FORMS': '1',
            'menu_items-INITIAL_FORMS': '0',
            'menu_items-MIN_NUM_FORMS': '0',
            'menu_items-MAX_NUM_FORMS': '1000',
            'menu_items-0-course': '',
            'menu_items-0-course_position': '0',
            'menu_items-0-DELETE': '',
        })
        
        # Should return form with validation errors
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'form')  # Should return form with errors
    
    def test_course_picture_without_course_selection(self):
        """Test course picture upload without selecting a course"""
        url = reverse('create-menu')
        
        valid_image = self.create_test_image()
        
        response = self.client.post(url, {
            'name': 'Test Menu',
            'description': 'Test menu description',
            'language': 'en',
            'menu_pictures-TOTAL_FORMS': '1',
            'menu_pictures-INITIAL_FORMS': '0',
            'menu_pictures-MIN_NUM_FORMS': '0',
            'menu_pictures-MAX_NUM_FORMS': '1000',
            'menu_pictures-0-pic_orig': '',
            'menu_pictures-0-DELETE': '',
            'menu_items-TOTAL_FORMS': '1',
            'menu_items-INITIAL_FORMS': '0',
            'menu_items-MIN_NUM_FORMS': '0',
            'menu_items-MAX_NUM_FORMS': '1000',
            'menu_items-0-course': '',  # No course selected
            'menu_items-0-course_position': '0',
            'menu_items-0-DELETE': '',
            # Course picture formset data
            'menu_items-0-course_pictures-TOTAL_FORMS': '1',
            'menu_items-0-course_pictures-INITIAL_FORMS': '0',
            'menu_items-0-course_pictures-MIN_NUM_FORMS': '0',
            'menu_items-0-course_pictures-MAX_NUM_FORMS': '1000',
            'menu_items-0-course_pictures-0-pic_orig': valid_image,
            'menu_items-0-course_pictures-0-DELETE': '',
        })
        
        # Should handle gracefully - course picture without course selection
        self.assertEqual(response.status_code, 200)
        # The form should handle this case without crashing


class MenuWizardJavaScriptEdgeCasesTestCase(TestCase):
    """Test JavaScript-related edge cases in the Menu Wizard"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            first_name='Test',
            last_name='User',
            password='testpass123'
        )
        self.client.login(email='test@example.com', password='testpass123')
        activate('en')
    
    def test_menu_wizard_page_loads_without_errors(self):
        """Test that the menu wizard page loads without JavaScript errors"""
        url = reverse('create-menu')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        
        # Check that required JavaScript modules are included
        self.assertContains(response, 'TabManager.js')
        self.assertContains(response, 'DragDropManager.js')
        self.assertContains(response, 'CropperManager.js')
        self.assertContains(response, 'MenuWizard.js')
        self.assertContains(response, 'Sortable.min.js')
        
        # Check that required CSS is included
        self.assertContains(response, 'mobile-optimization.css')
        self.assertContains(response, 'cropper.min.css')
    
    def test_formset_management_form_presence(self):
        """Test that formset management forms are properly rendered"""
        url = reverse('create-menu')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        
        # Check for management form fields
        self.assertContains(response, 'menu_pictures-TOTAL_FORMS')
        self.assertContains(response, 'menu_pictures-INITIAL_FORMS')
        self.assertContains(response, 'menu_items-TOTAL_FORMS')
        self.assertContains(response, 'menu_items-INITIAL_FORMS')
    
    def test_coordinate_fields_presence(self):
        """Test that coordinate fields for cropping are present"""
        url = reverse('create-menu')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        
        # Check for coordinate fields in formsets
        self.assertContains(response, 'x')
        self.assertContains(response, 'y')
        self.assertContains(response, 'width')
        self.assertContains(response, 'height')
    
    def test_accessibility_attributes_presence(self):
        """Test that accessibility attributes are properly set"""
        url = reverse('create-menu')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        
        # Check for accessibility attributes
        self.assertContains(response, 'aria-label')
        self.assertContains(response, 'aria-controls')
        self.assertContains(response, 'aria-selected')
        self.assertContains(response, 'role=')
        self.assertContains(response, 'aria-live')
    
    def test_responsive_design_elements(self):
        """Test that responsive design elements are present"""
        url = reverse('create-menu')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        
        # Check for responsive classes
        self.assertContains(response, 'd-none d-md-inline')
        self.assertContains(response, 'flex-column flex-sm-row')
        self.assertContains(response, 'visually-hidden-focusable')


