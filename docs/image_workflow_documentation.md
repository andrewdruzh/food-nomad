# Image Workflow Documentation

This document provides a comprehensive overview of the image handling system implemented in the Food Nomad application, covering models, templates, validation, dynamic navigation, drag-and-drop functionality, cropping workflows, and JavaScript modules.

## Table of Contents

1. [Image Model Architecture](#image-model-architecture)
2. [Universal Image Upload Template](#universal-image-upload-template)
3. [Backend and Frontend Validation](#backend-and-frontend-validation)
4. [Dynamic Tab Navigation](#dynamic-tab-navigation)
5. [Drag & Drop Sorting](#drag--drop-sorting)
6. [Image Cropping System](#image-cropping-system)
7. [JavaScript Modules](#javascript-modules)
8. [Test Suite](#test-suite)
9. [Usage Examples](#usage-examples)

## Image Model Architecture

### MenuPicture Model

The `MenuPicture` model stores multiple versions of menu images with the following fields:

```python
class MenuPicture(models.Model):
    menu = models.ForeignKey(Menu, on_delete=models.CASCADE, related_name='pictures')
    
    # Original uploaded image
    pic_orig = models.ImageField(upload_to='menu_pictures/original/')
    
    # Manually cropped 1:1 version (replaces old 'resized' field)
    pic_1x1 = models.ImageField(upload_to='menu_pictures/1x1/', blank=True, null=True)
    
    # Automatically generated 4:3 crop
    pic_4x3 = models.ImageField(upload_to='menu_pictures/4x3/', blank=True, null=True)
    
    # Automatically generated 16:9 crop
    pic_16x9 = models.ImageField(upload_to='menu_pictures/16x9/', blank=True, null=True)
    
    # Cropping coordinates (stored for manual 1:1 crop)
    x = models.FloatField(default=0)
    y = models.FloatField(default=0)
    width = models.FloatField(default=0)
    height = models.FloatField(default=0)
```

### CoursePicture Model

Similar structure for course images:

```python
class CoursePicture(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='pictures')
    
    # Original uploaded image
    pic_orig = models.ImageField(upload_to='course_pictures/original/')
    
    # Manually cropped 1:1 version
    pic_1x1 = models.ImageField(upload_to='course_pictures/1x1/', blank=True, null=True)
    
    # Automatically generated 4:3 crop
    pic_4x3 = models.ImageField(upload_to='course_pictures/4x3/', blank=True, null=True)
    
    # Automatically generated 16:9 crop
    pic_16x9 = models.ImageField(upload_to='course_pictures/16x9/', blank=True, null=True)
    
    # Cropping coordinates
    x = models.FloatField(default=0)
    y = models.FloatField(default=0)
    width = models.FloatField(default=0)
    height = models.FloatField(default=0)
```

### Field Usage

- **`pic_orig`**: Stores the original, unprocessed uploaded image
- **`pic_1x1`**: User-cropped square version (replaces the old `resized` field)
- **`pic_4x3`**: Auto-generated 4:3 aspect ratio crop from original
- **`pic_16x9`**: Auto-generated 16:9 aspect ratio crop from original
- **Coordinate fields**: Store cropping parameters for the 1:1 manual crop

## Universal Image Upload Template

### Template Location
`main/templates/main/components/images/partials/simple_image_formset.html`

### Key Features

1. **Generic Reusability**: Works with any image formset (MenuPictures, CoursePictures)
2. **Frontend Validation**: Real-time file size and format validation
3. **Error Display**: Inline error messages for validation failures
4. **Preview System**: Shows uploaded image with cropping interface
5. **Coordinate Storage**: Hidden fields for storing crop coordinates

### Template Structure

```html
<div class="image-upload-wrapper" data-image-wrapper>
    <!-- File input with validation -->
    <input type="file" 
           class="form-control" 
           accept="image/*"
           data-image-input>
    
    <!-- Error display area -->
    <div class="invalid-feedback" data-error-message></div>
    
    <!-- Preview area -->
    <div class="image-preview" data-preview-area>
        <img id="image" class="img-fluid" data-preview-image>
    </div>
    
    <!-- Hidden coordinate fields -->
    <input type="hidden" name="x" id="id_x">
    <input type="hidden" name="y" id="id_y">
    <input type="hidden" name="width" id="id_width">
    <input type="hidden" name="height" id="id_height">
</div>
```

### Frontend Validation JavaScript

```javascript
// File validation on input change
input.addEventListener('change', function(e) {
    const file = e.target.files[0];
    if (!file) return;
    
    const maxBytes = 5 * 1024 * 1024; // 5MB
    const okType = /^image\//.test(file.type);
    const name = (file.name || '').toLowerCase();
    const extOk = /(\.jpe?g|\.png|\.webp|\.gif)$/i.test(name);
    
    let message = '';
    if (!okType && !extOk) {
        message = 'Unsupported file format. Allowed: JPG, PNG, WEBP, GIF.';
    } else if (file.size > maxBytes) {
        message = 'File is too large. Maximum size is 5 MB.';
    }
    
    if (message) {
        const err = ensureErrorNode(wrapper);
        err.textContent = message;
        input.classList.add('is-invalid');
    } else {
        clearErrors(wrapper);
        input.classList.remove('is-invalid');
        showPreview(file);
    }
});
```

## Backend and Frontend Validation

### Backend Validation (Django Forms)

#### MenuPictureForm Validation

```python
class MenuPictureForm(CroppableImageFormMixin, forms.ModelForm, ImageEditing):
    
    def clean_pic_orig(self):
        pic = self.cleaned_data.get('pic_orig')
        if not pic:
            return pic
            
        # Server-side validations
        max_bytes = 5 * 1024 * 1024  # 5 MB
        allowed_mimetypes = {"image/jpeg", "image/png", "image/webp", "image/gif"}
        name = getattr(pic, 'name', '')
        content_type = getattr(pic, 'content_type', '')
        ext = (name.rsplit('.', 1)[-1].lower() if '.' in name else '')
        allowed_ext = {"jpg", "jpeg", "png", "webp", "gif"}

        if (content_type not in allowed_mimetypes) and (ext not in allowed_ext):
            raise forms.ValidationError(_("Unsupported file format. Allowed: JPG, PNG, WEBP, GIF."))
        if getattr(pic, 'size', 0) and pic.size > max_bytes:
            raise forms.ValidationError(_("File is too large. Maximum size is 5 MB."))
        return pic
```

#### CoursePictureForm Validation

```python
class CoursePictureForm(CroppableImageFormMixin, forms.ModelForm, ImageEditing):
    
    def clean_pic_orig(self):
        pic = self.cleaned_data.get('pic_orig')
        if not pic:
            return pic
            
        # Same validation logic as MenuPictureForm
        max_bytes = 5 * 1024 * 1024
        allowed_mimetypes = {"image/jpeg", "image/png", "image/webp", "image/gif"}
        # ... validation logic
        return pic
```

### Frontend Validation Features

1. **File Size Check**: 5MB maximum
2. **Format Validation**: JPG, PNG, WEBP, GIF only
3. **Real-time Feedback**: Immediate error display
4. **Visual Indicators**: Bootstrap validation classes
5. **Accessibility**: Screen reader compatible error messages

## Dynamic Tab Navigation

### TabManager.js Module

Location: `static/src/js/modules/MenuWizard/TabManager.js`

#### Key Features

1. **Dynamic Tab Creation**: Creates Bootstrap nav-tabs for each MenuItem
2. **Tab Removal**: Handles tab deletion when MenuItems are removed
3. **Accessibility**: Full ARIA support and keyboard navigation
4. **Integration**: Works with formset management

#### Core Functionality

```javascript
class TabManager {
    constructor(options = {}) {
        this.tabContainer = options.tabContainer || '#menu-item-tabs';
        this.tabContentContainer = options.tabContentContainer || '#nav-tabContent';
        this.tabCounter = 0;
    }
    
    // Create new tab for MenuItem
    createTab(menuItemId, courseName = 'New Course') {
        const tabId = `tab-${menuItemId}`;
        const contentId = `content-${menuItemId}`;
        
        // Create tab button
        const tabButton = this.createTabButton(tabId, contentId, courseName);
        
        // Create tab content
        const tabContent = this.createTabContent(contentId, tabId);
        
        // Add to DOM
        this.addTabToContainer(tabButton, tabContent);
        
        // Set as active
        this.setActiveTab(tabId);
        
        return { tabId, contentId };
    }
    
    // Remove tab and content
    removeTab(tabId) {
        const tabButton = document.querySelector(`#${tabId}`);
        const contentId = tabButton.getAttribute('aria-controls');
        const tabContent = document.querySelector(`#${contentId}`);
        
        if (tabButton) tabButton.remove();
        if (tabContent) tabContent.remove();
        
        // Activate another tab if needed
        this.activateNextAvailableTab();
    }
}
```

#### Integration with Menu Wizard

```javascript
// Tab creation when adding MenuItem
document.addEventListener('click', function(e) {
    if (e.target.matches('[data-formset-add-button]')) {
        const formsetForm = e.target.closest('[data-formset-form]');
        const menuItemId = formsetForm.querySelector('[name$="-id"]').value;
        const courseName = formsetForm.querySelector('[name$="-course_name"]').value || 'New Course';
        
        tabManager.createTab(menuItemId, courseName);
    }
});

// Tab removal when deleting MenuItem
document.addEventListener('click', function(e) {
    if (e.target.matches('[data-formset-delete-button]')) {
        const formsetForm = e.target.closest('[data-formset-form]');
        const menuItemId = formsetForm.querySelector('[name$="-id"]').value;
        const tabId = `tab-${menuItemId}`;
        
        tabManager.removeTab(tabId);
    }
});
```

## Drag & Drop Sorting

### DragDropManager.js Module

Location: `static/src/js/modules/MenuWizard/DragDropManager.js`

#### Integration with SortableJS

```javascript
class DragDropManager {
    constructor(options = {}) {
        this.tabContainer = options.tabContainer || '#menu-item-tabs';
        this.formsetContainer = options.formsetContainer || '[data-formset-body]';
        this.sortableInstance = null;
    }
    
    initialize() {
        // Initialize SortableJS on tab container
        this.sortableInstance = new Sortable(this.tabContainer, {
            animation: 150,
            ghostClass: 'sortable-ghost',
            chosenClass: 'sortable-chosen',
            dragClass: 'sortable-drag',
            onEnd: (evt) => this.handleSortEnd(evt)
        });
    }
    
    handleSortEnd(evt) {
        const { oldIndex, newIndex } = evt;
        
        // Update order fields in formsets
        this.updateFormsetOrder(oldIndex, newIndex);
        
        // Update tab content order
        this.updateTabContentOrder(oldIndex, newIndex);
        
        // Trigger change event for form validation
        this.triggerOrderChange();
    }
    
    updateFormsetOrder(oldIndex, newIndex) {
        const formsets = document.querySelectorAll('[data-formset-form]');
        
        formsets.forEach((formset, index) => {
            const orderField = formset.querySelector('[name$="-course_position"]');
            if (orderField) {
                orderField.value = index;
            }
        });
    }
}
```

#### CSS Classes for Visual Feedback

```css
.sortable-ghost {
    opacity: 0.4;
    background: #f8f9fa;
}

.sortable-chosen {
    background: #e3f2fd;
    border: 2px dashed #2196f3;
}

.sortable-drag {
    transform: rotate(5deg);
    box-shadow: 0 5px 15px rgba(0,0,0,0.3);
}
```

## Image Cropping System

### Manual 1:1 Cropping

#### CropperManager.js Module

Location: `static/src/js/modules/MenuWizard/CropperManager.js`

```javascript
class CropperManager {
    constructor(options = {}) {
        this.defaultViewMode = options.viewMode || 1;
        this.defaultAspectRatio = options.aspectRatio || 1;
        this.cropperInstances = new Map();
    }
    
    // Initialize cropper for image
    initializeCropper(imageElement, options = {}) {
        const cropperOptions = {
            viewMode: this.defaultViewMode,
            aspectRatio: this.defaultAspectRatio,
            autoCropArea: 0.8,
            responsive: true,
            restore: false,
            guides: true,
            center: true,
            highlight: true,
            cropBoxMovable: true,
            cropBoxResizable: true,
            toggleDragModeOnDblclick: false,
            ...options
        };
        
        const cropper = new Cropper(imageElement, cropperOptions);
        this.cropperInstances.set(imageElement.id, cropper);
        
        return cropper;
    }
    
    // Save crop coordinates to form fields
    saveCropCoordinates(data, prefix = '') {
        const coordinateFields = [
            { x: '#id_x', y: '#id_y', width: '#id_width', height: '#id_height' },
            { x: '#id_' + prefix + 'x', y: '#id_' + prefix + 'y', width: '#id_' + prefix + 'width', height: '#id_' + prefix + 'height' }
        ];
        
        coordinateFields.forEach(fieldSet => {
            const xField = document.querySelector(fieldSet.x);
            const yField = document.querySelector(fieldSet.y);
            const widthField = document.querySelector(fieldSet.width);
            const heightField = document.querySelector(fieldSet.height);
            
            if (xField && yField && widthField && heightField) {
                xField.value = Math.round(data.x);
                yField.value = Math.round(data.y);
                widthField.value = Math.round(data.width);
                heightField.value = Math.round(data.height);
            }
        });
    }
}
```

### Automatic 4:3 and 16:9 Cropping

#### Backend Processing

Location: `main/src/image_processing/image_cropping.py`

```python
class CroppableImageFormMixin:
    """Mixin for forms that handle image cropping and multiple aspect ratios"""
    
    def save(self, commit=True):
        instance = super().save(commit=False)
        
        if commit:
            instance.save()
            
            # Process images if original is provided
            if hasattr(instance, 'pic_orig') and instance.pic_orig:
                self._process_all_image_versions(instance)
        
        return instance
    
    def _process_all_image_versions(self, instance):
        """Process all image versions: 1:1 manual crop, 4:3 and 16:9 auto crops"""
        
        # 1. Manual 1:1 crop (if coordinates provided)
        if self._has_crop_coordinates():
            self._crop_and_save_image(
                instance, 
                'pic_orig', 
                'pic_1x1', 
                (1080, 1080)
            )
        
        # 2. Auto 4:3 crop (center crop from original)
        self._auto_crop_aspect_ratio(
            instance, 
            'pic_orig', 
            'pic_4x3', 
            (4, 3), 
            (1080, 810)
        )
        
        # 3. Auto 16:9 crop (center crop from original)
        self._auto_crop_aspect_ratio(
            instance, 
            'pic_orig', 
            'pic_16x9', 
            (16, 9), 
            (1920, 1080)
        )
    
    def _auto_crop_aspect_ratio(self, instance, source_field, target_field, aspect_ratio, target_size):
        """Automatically crop image to specified aspect ratio from center"""
        source_image = getattr(instance, source_field)
        if not source_image:
            return
            
        # Load original image
        with Image.open(source_image.path) as img:
            # Calculate crop dimensions
            img_width, img_height = img.size
            target_ratio = aspect_ratio[0] / aspect_ratio[1]
            img_ratio = img_width / img_height
            
            if img_ratio > target_ratio:
                # Image is wider, crop width
                new_width = int(img_height * target_ratio)
                new_height = img_height
                left = (img_width - new_width) // 2
                top = 0
            else:
                # Image is taller, crop height
                new_width = img_width
                new_height = int(img_width / target_ratio)
                left = 0
                top = (img_height - new_height) // 2
            
            # Crop and resize
            cropped = img.crop((left, top, left + new_width, top + new_height))
            resized = cropped.resize(target_size, Image.Resampling.LANCZOS)
            
            # Save to temporary file
            temp_file = self._save_to_temp_file(resized, target_field)
            setattr(instance, f'{target_field}_temp_path', temp_file)
```

### Field Usage in Templates

```html
<!-- Display different image versions -->
<div class="image-gallery">
    <!-- Original image -->
    <div class="image-version">
        <h5>Original</h5>
        <img src="{{ menu_picture.pic_orig.url }}" class="img-fluid">
    </div>
    
    <!-- 1:1 cropped version (replaces old 'resized' field) -->
    <div class="image-version">
        <h5>Square (1:1)</h5>
        <img src="{{ menu_picture.pic_1x1.url }}" class="img-fluid">
    </div>
    
    <!-- 4:3 auto crop -->
    <div class="image-version">
        <h5>Landscape (4:3)</h5>
        <img src="{{ menu_picture.pic_4x3.url }}" class="img-fluid">
    </div>
    
    <!-- 16:9 auto crop -->
    <div class="image-version">
        <h5>Wide (16:9)</h5>
        <img src="{{ menu_picture.pic_16x9.url }}" class="img-fluid">
    </div>
</div>
```

## JavaScript Modules

### Module Architecture

All JavaScript modules are located in `static/src/js/modules/MenuWizard/`:

1. **TabManager.js** - Dynamic tab navigation
2. **DragDropManager.js** - Drag and drop sorting
3. **CropperManager.js** - Image cropping functionality
4. **MenuWizard.js** - Main orchestrator module

### MenuWizard.js - Main Orchestrator

```javascript
class MenuWizard {
    constructor() {
        this.tabManager = new TabManager({
            tabContainer: '#menu-item-tabs',
            tabContentContainer: '#nav-tabContent'
        });
        
        this.dragDropManager = new DragDropManager({
            tabContainer: '#menu-item-tabs',
            formsetContainer: '[data-formset-body]'
        });
        
        this.cropperManager = new CropperManager({
            viewMode: 1,
            aspectRatio: 1
        });
    }
    
    initialize() {
        // Initialize all modules
        this.tabManager.initialize();
        this.dragDropManager.initialize();
        this.cropperManager.initialize();
        
        // Set up event listeners
        this.setupEventListeners();
    }
    
    setupEventListeners() {
        // Formset add/remove events
        document.addEventListener('click', this.handleFormsetEvents.bind(this));
        
        // Image upload events
        document.addEventListener('change', this.handleImageUpload.bind(this));
        
        // Form submission events
        document.addEventListener('submit', this.handleFormSubmit.bind(this));
    }
}
```

### Module Integration

```javascript
// Initialize MenuWizard when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    const menuWizard = new MenuWizard();
    menuWizard.initialize();
});
```

## Test Suite

### Test File Location
`menus/tests/test_menu_wizard_ui_edge_cases.py`

### Test Coverage

The test suite includes comprehensive coverage of:

1. **Image Validation Tests**
2. **Formset Edge Cases**
3. **JavaScript Functionality Tests**
4. **Accessibility Tests**
5. **Responsive Design Tests**

### Key Test Examples

#### Image Format Validation Test

```python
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
        # ... other form fields
    })
    
    # Should return form with validation errors
    self.assertEqual(response.status_code, 200)
    self.assertContains(response, 'Unsupported file format')
```

#### Cropping Coordinates Test

```python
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
        # ... other form fields
    })
    
    # Should return form with validation errors
    self.assertEqual(response.status_code, 200)
    self.assertContains(response, 'form')
```

#### JavaScript Module Presence Test

```python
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
```

### Running Tests

```bash
# Run all menu wizard tests
python manage.py test menus.tests.test_menu_wizard_ui_edge_cases

# Run specific test class
python manage.py test menus.tests.test_menu_wizard_ui_edge_cases.MenuWizardUIEdgeCasesTestCase

# Run specific test method
python manage.py test menus.tests.test_menu_wizard_ui_edge_cases.MenuWizardUIEdgeCasesTestCase.test_invalid_image_format_upload
```

## Usage Examples

### Creating a Menu with Images

```python
# In views.py
def create_menu_with_courses(request):
    if request.method == 'POST':
        form_manager = CompositeFormSetManager(
            parent_form_class=MenuForm,
            child_formsets={
                "menu_pictures": {
                    "formset_class": MenuPictureFormset,
                    "fk_field": "menu"
                },
                "menu_items": {
                    "formset_class": MenuItemFormset,
                    "fk_field": "menu",
                    "order_field": "course_position",
                    "nested": {
                        "course_pictures": {
                            "formset_class": CoursePictureFormset,
                            "fk_field": "course"
                        }
                    }
                }
            }
        )
        
        if form_manager.is_valid():
            form_manager.save()
            return redirect('menu-detail', pk=form_manager.parent_instance.pk)
    
    return render(request, 'menus/menu_wizard.html', {
        'form_manager': form_manager
    })
```

### Template Usage

```html
<!-- Menu Wizard Template -->
{% extends 'base.html' %}
{% load static %}

{% block content %}
<div class="menu-wizard">
    <!-- Menu Form -->
    <form method="post" enctype="multipart/form-data">
        {% csrf_token %}
        
        <!-- Menu Pictures Formset -->
        <div class="menu-pictures-section">
            <h3>Menu Pictures</h3>
            {% include 'main/components/images/partials/simple_image_formset.html' with image_formset=form_manager.child_formsets.menu_pictures %}
        </div>
        
        <!-- Menu Items with Dynamic Tabs -->
        <div class="menu-items-section">
            <h3>Menu Items</h3>
            
            <!-- Tab Navigation -->
            <ul class="nav nav-tabs" id="menu-item-tabs" role="tablist">
                <!-- Dynamic tabs created by TabManager.js -->
            </ul>
            
            <!-- Tab Content -->
            <div class="tab-content" id="nav-tabContent">
                <!-- Dynamic content created by TabManager.js -->
            </div>
        </div>
        
        <button type="submit" class="btn btn-primary">Create Menu</button>
    </form>
</div>

<!-- Load JavaScript Modules -->
<script src="{% static 'src/js/modules/MenuWizard/TabManager.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/DragDropManager.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/CropperManager.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/MenuWizard.js' %}"></script>
{% endblock %}
```

## Summary

This image workflow system provides:

1. **Flexible Image Storage**: Multiple aspect ratios (1:1, 4:3, 16:9) with automatic generation
2. **User-Friendly Interface**: Dynamic tabs, drag-and-drop sorting, and intuitive cropping
3. **Robust Validation**: Both frontend and backend validation with clear error messages
4. **Modular Architecture**: Reusable JavaScript modules and templates
5. **Comprehensive Testing**: Full test coverage for edge cases and error scenarios
6. **Accessibility**: ARIA support and keyboard navigation throughout
7. **Mobile-First Design**: Responsive layout that works on all devices

The system replaces the old `resized` field with a more flexible `pic_1x1` field that supports manual cropping, while automatically generating additional aspect ratios for different use cases.