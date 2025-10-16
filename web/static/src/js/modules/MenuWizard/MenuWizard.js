/**
 * MenuWizard - Main module that integrates TabManager, DragDropManager, and CropperManager
 * 
 * This module serves as the main entry point and coordinator for all menu wizard functionality.
 * It initializes and manages the interaction between different specialized modules.
 */

// Prevent duplicate class declaration
if (typeof MenuWizard === 'undefined') {
class MenuWizard {
    constructor(options = {}) {
        this.options = {
            formset: options.formset || document.getElementById('formset'),
            navTab: options.navTab || document.getElementById('nav-tab'),
            tabContent: options.tabContent || document.getElementById('nav-tabContent'),
            menuForm: options.menuForm || document.getElementById('menu-form'),
            ...options
        };

        // Initialize managers
        this.tabManager = null;
        this.dragDropManager = null;
        this.cropperManager = null;

        this.init();
    }

    init() {
        if (!this.options.formset) {
            console.warn('MenuWizard: Formset element not found');
            return;
        }

        this.initializeManagers();
        this.setupFormValidation();
        this.setupWindowResize();
    }

    /**
     * Initialize all manager modules
     */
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

        // Initialize existing tabs
        this.tabManager.initializeExistingTabs();
    }

    /**
     * Setup form validation and submission
     */
    setupFormValidation() {
        if (!this.options.menuForm) return;

        this.options.menuForm.addEventListener('submit', async (e) => {
            await this.handleFormSubmit(e);
        });
    }

    /**
     * Handle form submission with validation
     */
    async handleFormSubmit(e) {
        e.preventDefault();
        const submitBtn = this.options.menuForm.querySelector('button[type="submit"], .btn.btn-primary');

        // Require at least one non-deleted course form
        this.clearFormsetInlineError();
        if (this.countNonDeletedMenuItems() === 0) {
            this.switchToCourseTab();
            this.showFormsetInlineError('Please add at least one course to the menu.');
            if (submitBtn) submitBtn.disabled = false;
            return;
        }

        if (submitBtn) submitBtn.disabled = true;
        
        try {
            const formData = new FormData(this.options.menuForm);
            const csrfField = this.options.menuForm.querySelector('input[name="csrfmiddlewaretoken"]');
            const csrfToken = csrfField ? csrfField.value : null;
            
            const response = await fetch(this.options.menuForm.action || window.location.href, {
                method: 'POST',
                body: formData,
                credentials: 'same-origin',
                headers: csrfToken ? { 
                    'X-CSRFToken': csrfToken, 
                    'X-Requested-With': 'XMLHttpRequest' 
                } : { 
                    'X-Requested-With': 'XMLHttpRequest' 
                }
            });
            
            if (response.ok) {
                // Force a clean GET load to reset the form and reflect saved state
                window.location.replace(window.location.pathname + window.location.search);
            } else {
                // On validation errors, reload to let server render errors
                window.location.replace(window.location.pathname + window.location.search);
            }
        } catch (error) {
            console.error('Form submission error:', error);
            // As a fallback, still try a hard reload
            window.location.replace(window.location.pathname + window.location.search);
        } finally {
            if (submitBtn) submitBtn.disabled = false;
        }
    }

    /**
     * Count non-deleted menu items
     */
    countNonDeletedMenuItems() {
        const forms = this.options.formset ? this.options.formset.querySelectorAll('[data-formset-form]') : [];
        return Array.from(forms).filter(div => {
            const del = div.querySelector('input[name$="-DELETE"]');
            const markedDeleted = (del && del.checked) || div.hasAttribute('data-formset-form-deleted');
            return !markedDeleted;
        }).length;
    }

    /**
     * Show inline error message
     */
    showFormsetInlineError(message) {
        if (!this.options.formset) return;
        
        let err = this.options.formset.querySelector('.formset-inline-error');
        if (!err) {
            err = document.createElement('div');
            err.className = 'alert alert-danger formset-inline-error mt-3';
            const nav = this.options.formset.querySelector('nav');
            if (nav && nav.nextSibling) {
                this.options.formset.insertBefore(err, nav.nextSibling);
            } else {
                this.options.formset.prepend(err);
            }
        }
        err.textContent = message;
        try { 
            err.scrollIntoView({ behavior: 'smooth', block: 'center' }); 
        } catch (_) {}
    }

    /**
     * Clear inline error message
     */
    clearFormsetInlineError() {
        if (!this.options.formset) return;
        const err = this.options.formset.querySelector('.formset-inline-error');
        if (err) err.remove();
    }

    /**
     * Switch to course tab
     */
    switchToCourseTab() {
        const courseTabBtn = document.getElementById('pills-course-tab');
        if (courseTabBtn) {
            courseTabBtn.click();
        }
    }

    /**
     * Setup window resize handling
     */
    setupWindowResize() {
        let resizeTimeout;
        window.addEventListener('resize', () => {
            clearTimeout(resizeTimeout);
            resizeTimeout = setTimeout(() => {
                this.handleWindowResize();
            }, 250);
        });
    }

    /**
     * Handle window resize
     */
    handleWindowResize() {
        if (this.dragDropManager) {
            this.dragDropManager.handleResize();
        }
    }

    /**
     * Get tab manager instance
     */
    getTabManager() {
        return this.tabManager;
    }

    /**
     * Get drag drop manager instance
     */
    getDragDropManager() {
        return this.dragDropManager;
    }

    /**
     * Get cropper manager instance
     */
    getCropperManager() {
        return this.cropperManager;
    }

    /**
     * Update tab order (delegates to DragDropManager)
     */
    updateTabOrder(orderArray) {
        if (this.dragDropManager) {
            this.dragDropManager.setTabOrder(orderArray);
        }
    }

    /**
     * Move tab to position (delegates to DragDropManager)
     */
    moveTabToPosition(formsetId, position) {
        if (this.dragDropManager) {
            this.dragDropManager.moveTabToPosition(formsetId, position);
        }
    }

    /**
     * Add new tab (delegates to TabManager)
     */
    addTab(formsetId, title, activate = true) {
        if (this.tabManager) {
            this.tabManager.addTab(formsetId, title, activate);
        }
    }

    /**
     * Remove tab (delegates to TabManager)
     */
    removeTab(formsetId) {
        if (this.tabManager) {
            this.tabManager.removeTabAndPane(formsetId);
        }
    }

    /**
     * Activate tab (delegates to TabManager)
     */
    activateTab(formsetId) {
        if (this.tabManager) {
            this.tabManager.activateTab(formsetId);
        }
    }

    /**
     * Clear cropper (delegates to CropperManager)
     */
    clearCropper(context) {
        if (this.cropperManager) {
            this.cropperManager.clearCropperAndImage(context);
        }
    }

    /**
     * Destroy all managers and cleanup
     */
    destroy() {
        if (this.dragDropManager) {
            this.dragDropManager.destroy();
        }
        
        if (this.cropperManager) {
            this.cropperManager.destroy();
        }
        
        // TabManager doesn't need explicit destruction
        this.tabManager = null;
        this.dragDropManager = null;
        this.cropperManager = null;
    }
}

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = MenuWizard;
} else if (typeof window !== 'undefined') {
    window.MenuWizard = MenuWizard;
}

} // End of if (typeof MenuWizard === 'undefined')
