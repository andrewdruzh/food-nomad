# MenuWizard Module Migration Guide

## Overview

This document describes the migration from monolithic JavaScript files to a modular architecture for the MenuWizard functionality. The refactoring improves code maintainability, reusability, and separation of concerns.

## Architecture Changes

### Before: Monolithic Structure
```
web/static/src/js/scripts/
├── create_menu_wizard.js     
└── cropper_script.js          
```


### After: Modular Structure
```
web/static/src/js/modules/MenuWizard/
├── TabManager.js              # Tab management functionality
├── DragDropManager.js         # Drag & drop functionality
├── CropperManager.js          # Image cropping functionality
├── MenuWizard.js              # Main coordinator
├── init.js                    # Unified initialization
└── index.js                   # Module exports
```

## Module Descriptions

### TabManager.js
**Purpose:** Manages dynamic tab creation, switching, and deletion

**Key Features:**
- Dynamic tab creation and management
- Tab switching and activation
- Tab deletion with confirmation
- Accessibility support (ARIA, keyboard navigation)
- Responsive design for mobile/tablet
- Integration with formset forms

**Example Usage:**
```javascript
// From TabManager.js constructor
constructor(options = {}) {
    this.formset = options.formset || document.getElementById('formset');
    this.navTab = options.navTab || this.formset?.querySelector('#nav-tab');
    this.tabContent = options.tabContent || this.formset?.querySelector('#nav-tabContent');
    this.isMobile = window.innerWidth <= 768;
    this.isTablet = window.innerWidth > 768 && window.innerWidth <= 1024;
    
    this.init();
}

// Tab creation example
addTab(formsetId, title, activate = true) {
    if (!this.navTab || document.getElementById(`nav-item_${formsetId}`)) {
        return;
    }
    // ... tab creation logic
}
```

### DragDropManager.js
**Purpose:** Handles drag and drop functionality for tab reordering

**Key Features:**
- Sortable tabs with SortableJS integration
- Responsive drag and drop (mobile/tablet optimized)
- Order input synchronization
- Visual feedback during drag operations
- Touch-friendly configuration

**Example Usage:**
```javascript
// From DragDropManager.js
initializeSortable() {
    if (!window.Sortable) {
        console.warn('DragDropManager: SortableJS not available');
        return;
    }

    this.sortableInstance = Sortable.create(this.navTab, {
        ...this.sortableConfig,
        draggable: '.nav-item',
        filter: '#add-formset',
        handle: this.isMobile ? '.tab-title' : undefined,
        onMove: (evt) => {
            return !(evt.related && evt.related.id === 'add-formset');
        },
        onEnd: (evt) => {
            this.updateOrderInputs();
        }
    });
}
```

### CropperManager.js
**Purpose:** Manages image cropping functionality

**Key Features:**
- Cropper.js integration and initialization
- Real-time coordinate capture and storage
- Multiple field naming pattern support
- Modal and inline cropping support
- Form integration (simple forms and formsets)
- Preview generation and management

**Example Usage:**
```javascript
// From CropperManager.js
initializeCropper($image, viewMode = null, aspectRatio = null, minCropBoxWidth = null, minCropBoxHeight = null, previewSelector = null) {
    // Use defaults if not provided
    viewMode = viewMode || this.defaultViewMode;
    aspectRatio = aspectRatio || this.defaultAspectRatio;
    minCropBoxWidth = minCropBoxWidth || this.defaultMinCropBoxWidth;
    minCropBoxHeight = minCropBoxHeight || this.defaultMinCropBoxHeight;
    previewSelector = previewSelector || this.defaultPreviewSelector;

    // Initialize new cropper
    $image.cropper({
        viewMode: viewMode,
        aspectRatio: aspectRatio,
        minCropBoxWidth: minCropBoxWidth,
        minCropBoxHeight: minCropBoxHeight,
        preview: previewSelector,
        crop: (event) => {
            this.handleCropEvent($image, event);
        }
    });
}
```

### MenuWizard.js
**Purpose:** Main coordinator that integrates all modules

**Key Features:**
- Initializes and manages all sub-modules
- Handles form validation and submission
- Provides unified API for all functionality
- Manages module interactions and dependencies

**Example Usage:**
```javascript
// From MenuWizard.js
initializeManagers() {
    // Initialize TabManager
    this.tabManager = new TabManager({
        formset: this.options.formset,
        navTab: this.options.navTab,
        tabContent: this.options.tabContent
    });

    // Initialize DragDropManager
    this.dragDropManager = new DragDropManager({
        navTab: this.options.navTab
    });

    // Initialize CropperManager
    this.cropperManager = new CropperManager({
        viewMode: 1,
        aspectRatio: 1/1,
        minCropBoxWidth: 200,
        minCropBoxHeight: 200,
        previewSelector: '.js-crop-preview'
    });
}
```

### init.js
**Purpose:** Unified initialization script that prevents duplicate loading

**Key Features:**
- Prevents multiple initializations
- Manages global instances
- Provides backward compatibility
- Ensures modules load only once

**Example Usage:**
```javascript
// From init.js
// Prevent multiple initializations
if (!window.MenuWizardInitialized) {
    window.MenuWizardInitialized = true;
    
    // Global instances
    window.menuWizard = null;
    window.globalCropperManager = null;
    
    // Initialize when DOM is ready
    document.addEventListener('DOMContentLoaded', function() {
        // Initialize CropperManager if not already initialized
        if (!window.globalCropperManager && typeof CropperManager !== 'undefined') {
            window.globalCropperManager = new CropperManager({
                viewMode: 1,
                aspectRatio: 1/1,
                minCropBoxWidth: 200,
                minCropBoxHeight: 200,
                previewSelector: '.js-crop-preview'
            });
        }
    });
}
```

## HTML Template Changes

### Before: Monolithic Script Loading
```html
<!-- Old approach -->
<script src="{% static 'src/js/scripts/create_menu_wizard.js' %}"></script>
<script src="{% static 'src/js/scripts/cropper_script.js' %}"></script>
```

### After: Modular Script Loading
```html
<!-- New approach -->
<!-- Load MenuWizard modules in correct order -->
<script src="{% static 'src/js/modules/MenuWizard/TabManager.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/DragDropManager.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/CropperManager.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/MenuWizard.js' %}"></script>

<!-- Initialize MenuWizard with unified initialization -->
<script src="{% static 'src/js/modules/MenuWizard/init.js' %}"></script>
```

## Duplicate Prevention

All modules include duplicate prevention mechanisms:

```javascript
// From TabManager.js
// Prevent duplicate class declaration
if (typeof TabManager === 'undefined') {
class TabManager {
    // ... class implementation
}

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = TabManager;
} else if (typeof window !== 'undefined') {
    window.TabManager = TabManager;
}

} // End of if (typeof TabManager === 'undefined')
```

## Backward Compatibility

The modular system maintains backward compatibility through legacy function exports:

```javascript
// From init.js
// Legacy function exports for backward compatibility
window.initializeCropper = function($image, viewMode, aspectRatio, minCropBoxWidth, minCropBoxHeight, previewSelector) {
    if (window.globalCropperManager) {
        window.globalCropperManager.initializeCropper($image, viewMode, aspectRatio, minCropBoxWidth, minCropBoxHeight, previewSelector);
    }
};

window.getCropData = function($image, formPrefix) {
    if (window.globalCropperManager) {
        return window.globalCropperManager.getCropData($image, formPrefix);
    }
    return null;
};

window.clearCropperAndImage = function(context) {
    if (window.globalCropperManager) {
        window.globalCropperManager.clearCropperAndImage(context);
    }
};
```

## Usage Examples

### Basic Initialization
```javascript
// The init.js script automatically initializes everything
// No manual initialization required
```

### Accessing Module Instances
```javascript
// Access the main MenuWizard instance
const menuWizard = window.menuWizard;

// Access individual managers
const tabManager = menuWizard.getTabManager();
const dragDropManager = menuWizard.getDragDropManager();
const cropperManager = menuWizard.getCropperManager();
```

### Programmatic Tab Management
```javascript
// Add a new tab
menuWizard.addTab('courses-1', 'New Course', true);

// Remove a tab
menuWizard.removeTab('courses-1');

// Activate a tab
menuWizard.activateTab('courses-1');
```

### Drag and Drop Operations
```javascript
// Move tab to specific position
menuWizard.moveTabToPosition('courses-1', 2);

// Update tab order
menuWizard.updateTabOrder(['courses-0', 'courses-2', 'courses-1']);
```

## File Structure Summary

```
web/static/src/js/
├── modules/MenuWizard/                    # ACTIVE MODULAR FILES
│   ├── TabManager.js                      # Tab management 
│   ├── DragDropManager.js                 # Drag & drop 
│   ├── CropperManager.js                  # Image cropping 
│   ├── MenuWizard.js                      # Main coordinator 
│   ├── init.js                            # Unified initialization 
│   ├── index.js                           # Module exports 
│   └── MODULE_MIGRATION_GUIDE.md          # This documentation
├── scripts/
│   ├── create_menu_wizard.js              # ORIGINAL (deprecated, not used)
│   └── cropper_script.js                  # ORIGINAL (deprecated, not used)
```

### File Status Explanation

** ACTIVE FILES (Currently Used):**
- **`modules/MenuWizard/`** - All modular files are actively used in HTML templates
- **`TabManager.js`** - Used in menu creation wizards
- **`DragDropManager.js`** - Used for tab reordering functionality  
- **`CropperManager.js`** - Used in image cropping forms
- **`MenuWizard.js`** - Main coordinator used in all wizards
- **`init.js`** - Unified initialization used in all templates

** DEPRECATED FILES (Not Used):**
- **`create_menu_wizard.js`** - Original monolithic file - **NO LONGER LOADED**
- **`cropper_script.js`** - Original monolithic file  - **NO LONGER LOADED**

** DELETED FILES (Removed during cleanup):**
- **`create_menu_wizard_refactored.js`** - Temporary refactored file (deleted)
- **`cropper_script_refactored.js`** - Temporary refactored file (deleted)
- **`README.md`** - Old documentation (deleted)
- **`MIGRATION_GUIDE.md`** - Old documentation (deleted)
- **`test.html`** - Test files (deleted)
- **`integration_test.html`** - Test files (deleted)

### Why Original Files Are "Not Used"

1. **HTML Templates Updated**: All HTML templates now load modular files instead of original monolithic files
2. **No Script Tags**: No `<script>` tags reference the original files anymore
3. **Replaced by Modules**: Functionality moved to separate, focused modules
4. **Kept for Reference**: Original files kept in `scripts/` folder for historical reference only

### Current Usage in HTML Templates

** ACTIVE USAGE (Modular Files):**

**Menu Creation Wizard:**
```html
<!-- food-nomad_private-mirror-0/web/menus/templates/menus/partials/_menu_item_with_pictures_composite.html -->
<script src="{% static 'src/js/modules/MenuWizard/TabManager.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/DragDropManager.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/CropperManager.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/MenuWizard.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/init.js' %}"></script>
```

**Dinner Creation Wizard:**
```html
<!-- food-nomad_private-mirror-0/web/dinner/templates/dinner/create_dinner_wizard.html -->
<script src="{% static 'src/js/modules/MenuWizard/TabManager.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/DragDropManager.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/CropperManager.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/MenuWizard.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/init.js' %}"></script>
```

**Image Cropping Forms:**
```html
<!-- food-nomad_private-mirror-0/web/main/templates/main/components/images/image_cropping_form.html -->
<script src="{% static 'src/js/modules/MenuWizard/CropperManager.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/init.js' %}"></script>
```

** NO LONGER USED (Original Files):**

**Before Migration:**
```html
<!-- OLD APPROACH - NO LONGER USED -->
<script src="{% static 'src/js/scripts/create_menu_wizard.js' %}"></script>
<script src="{% static 'src/js/scripts/cropper_script.js' %}"></script>
```

**After Migration:**
```html
<!-- NEW APPROACH - CURRENTLY USED -->
<script src="{% static 'src/js/modules/MenuWizard/TabManager.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/DragDropManager.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/CropperManager.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/MenuWizard.js' %}"></script>
<script src="{% static 'src/js/modules/MenuWizard/init.js' %}"></script>
```

## Dependencies

- **SortableJS**: Required for DragDropManager
- **Cropper.js**: Required for CropperManager
- **jQuery**: Used by CropperManager for DOM manipulation
- **Bootstrap**: Used for modal and UI components
- **HTMX**: Used for dynamic content loading

## Browser Support

- Modern browsers with ES6+ support
- Mobile browsers with touch support
- Screen reader compatibility (ARIA attributes)
- Keyboard navigation support
