/**
 * MenuWizard Initialization Script
 * 
 * This script ensures that MenuWizard modules are loaded only once
 * and provides a unified initialization point.
 */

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
            
            console.log('CropperManager initialized');
        }
        
        // Initialize MenuWizard if not already initialized and required elements exist
        if (!window.menuWizard && typeof MenuWizard !== 'undefined') {
            const formset = document.getElementById('formset');
            const navTab = document.getElementById('nav-tab');
            const tabContent = document.getElementById('nav-tabContent');
            const menuForm = document.getElementById('menu-form');
            
            if (formset && navTab) {
                window.menuWizard = new MenuWizard({
                    formset: formset,
                    navTab: navTab,
                    tabContent: tabContent,
                    menuForm: menuForm
                });
                
                console.log('MenuWizard initialized with modular architecture');
            } else {
                console.log('MenuWizard: Required elements not found, skipping initialization');
            }
        }
    });
}
