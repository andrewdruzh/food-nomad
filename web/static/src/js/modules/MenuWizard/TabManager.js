/**
 * TabManager - Module for managing dynamic tabs in menu wizard
 * 
 * Features:
 * - Create and manage tabs dynamically
 * - Tab switching and activation
 * - Tab deletion with confirmation
 * - Accessibility support (ARIA, keyboard navigation)
 * - Responsive design for mobile/tablet
 * - Integration with formset forms
 */

// Prevent duplicate class declaration
if (typeof TabManager === 'undefined') {
class TabManager {
    constructor(options = {}) {
        this.formset = options.formset || document.getElementById('formset');
        this.navTab = options.navTab || this.formset?.querySelector('#nav-tab');
        this.tabContent = options.tabContent || this.formset?.querySelector('#nav-tabContent');
        this.isMobile = window.innerWidth <= 768;
        this.isTablet = window.innerWidth > 768 && window.innerWidth <= 1024;
        
        this.init();
    }

    init() {
        if (!this.formset || !this.navTab) {
            console.warn('TabManager: Required elements not found');
            return;
        }

        this.setupEventListeners();
        this.setupAccessibility();
    }

    /**
     * Get responsive CSS classes based on device type
     */
    getResponsiveClasses() {
        return {
            tabButton: this.isMobile ? 'btn btn-sm' : 'nav-link',
            tabContainer: this.isMobile ? 'd-flex flex-wrap gap-1' : 'nav nav-tabs'
        };
    }

    /**
     * Setup event listeners for tab interactions
     */
    setupEventListeners() {
        // Tab click handling
        this.navTab.addEventListener('click', (e) => this.handleTabClick(e));
        
        // Form deletion handling
        this.formset.addEventListener('formDeletedJS', (e) => this.handleFormDeleted(e));
        
        // Form addition handling
        this.formset.addEventListener('formAddedJS', (e) => this.handleFormAdded(e));
        
        // Tab title updates from form fields
        this.formset.addEventListener('input', (e) => this.handleFormInput(e));
        this.formset.addEventListener('change', (e) => this.handleFormChange(e));
    }

    /**
     * Setup accessibility features
     */
    setupAccessibility() {
        // Create announcements container if it doesn't exist
        if (!document.getElementById('tab-announcements')) {
            const announcements = document.createElement('div');
            announcements.id = 'tab-announcements';
            announcements.setAttribute('aria-live', 'polite');
            announcements.setAttribute('aria-atomic', 'true');
            announcements.style.position = 'absolute';
            announcements.style.left = '-10000px';
            announcements.style.width = '1px';
            announcements.style.height = '1px';
            announcements.style.overflow = 'hidden';
            document.body.appendChild(announcements);
        }
    }

    /**
     * Announce message to screen readers
     */
    announceToScreenReader(message, priority = 'polite') {
        const announcements = document.getElementById('tab-announcements');
        if (announcements) {
            announcements.setAttribute('aria-live', priority);
            announcements.textContent = message;
            setTimeout(() => {
                announcements.textContent = '';
            }, 2000);
        }
    }

    /**
     * Set focus and announce tab switch
     */
    setTabFocus(tabElement) {
        if (tabElement) {
            tabElement.focus();
            const tabTitle = tabElement.querySelector('.tab-title')?.textContent || tabElement.textContent.trim();
            this.announceToScreenReader(`Switched to ${tabTitle} tab`);
            
            // Update aria-selected for all tabs
            const allTabs = document.querySelectorAll('[role="tab"]');
            allTabs.forEach(tab => {
                tab.setAttribute('aria-selected', tab === tabElement ? 'true' : 'false');
            });
        }
    }

    /**
     * Extract formset ID from form element
     */
    getFormsetId(form) {
        const idInput = form.querySelector('input[type="hidden"][name$="-id"]');
        return idInput ? idInput.id.replace(/^id_/, '').replace('-id', '') : '';
    }

    /**
     * Create a new tab
     */
    addTab(formsetId, title, activate = true) {
        if (!this.navTab || document.getElementById(`nav-item_${formsetId}`)) {
            return;
        }

        const responsiveClasses = this.getResponsiveClasses();
        
        // Create nav item
        const navItem = document.createElement('li');
        navItem.className = this.isMobile ? 'nav-item position-relative flex-shrink-0' : 'nav-item position-relative';
        navItem.id = `nav-item_${formsetId}`;
        navItem.setAttribute('role', 'presentation');
        navItem.setAttribute('draggable', 'false');

        // Create tab button
        const button = document.createElement('button');
        button.className = this.isMobile ? 'btn btn-outline-secondary btn-sm position-relative' : 'nav-link position-relative pe-4';
        button.type = 'button';
        button.id = `button_${formsetId}-tab`;
        button.setAttribute('role', 'tab');
        button.setAttribute('aria-controls', `nav_${formsetId}`);
        button.setAttribute('aria-label', `Course: ${title}`);

        // Add keyboard navigation
        this.setupTabKeyboardNavigation(button);

        // Create title span
        const spanTitle = document.createElement('span');
        spanTitle.className = 'tab-title';
        spanTitle.textContent = title;
        button.appendChild(spanTitle);

        // Create close button
        const closeBtn = this.createCloseButton(formsetId, title);
        button.appendChild(closeBtn);
        navItem.appendChild(button);

        // Insert before add button
        const addBtnLi = this.navTab.querySelector('#add-formset');
        this.navTab.insertBefore(navItem, addBtnLi);

        if (activate) {
            this.activateTab(formsetId);
        }
    }

    /**
     * Setup keyboard navigation for tab buttons
     */
    setupTabKeyboardNavigation(button) {
        button.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                button.click();
                this.announceToScreenReader('Tab activated');
            } else if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
                this.handleArrowKeyNavigation(e, button);
            } else if (e.key === 'Home') {
                this.jumpToFirstTab();
                e.preventDefault();
            } else if (e.key === 'End') {
                this.jumpToLastTab();
                e.preventDefault();
            } else if (e.key === 'Delete' || e.key === 'Backspace') {
                this.deleteTabWithKeyboard(button);
                e.preventDefault();
            }
        });
    }

    /**
     * Handle arrow key navigation between tabs
     */
    handleArrowKeyNavigation(e, currentButton) {
        const tabs = Array.from(this.navTab.querySelectorAll('.nav-link:not([aria-current="add-form"])'));
        const currentIndex = tabs.indexOf(currentButton);
        let nextIndex;
        
        if (e.key === 'ArrowLeft') {
            nextIndex = currentIndex > 0 ? currentIndex - 1 : tabs.length - 1;
        } else {
            nextIndex = currentIndex < tabs.length - 1 ? currentIndex + 1 : 0;
        }
        
        if (tabs[nextIndex]) {
            tabs[nextIndex].focus();
            this.announceToScreenReader(`Navigated to ${tabs[nextIndex].textContent.trim()} tab`);
        }
        e.preventDefault();
    }

    /**
     * Jump to first tab
     */
    jumpToFirstTab() {
        const firstTab = this.navTab.querySelector('.nav-link:not([aria-current="add-form"])');
        if (firstTab) {
            firstTab.focus();
            this.announceToScreenReader('Jumped to first tab');
        }
    }

    /**
     * Jump to last tab
     */
    jumpToLastTab() {
        const tabs = Array.from(this.navTab.querySelectorAll('.nav-link:not([aria-current="add-form"])'));
        const lastTab = tabs[tabs.length - 1];
        if (lastTab) {
            lastTab.focus();
            this.announceToScreenReader('Jumped to last tab');
        }
    }

    /**
     * Delete tab with keyboard
     */
    deleteTabWithKeyboard(button) {
        const closeBtn = button.querySelector('.btn-close-sm');
        if (closeBtn) {
            closeBtn.click();
            this.announceToScreenReader('Tab deleted');
        }
    }

    /**
     * Create close button for tab
     */
    createCloseButton(formsetId, title) {
        const closeBtn = document.createElement('button');
        closeBtn.className = 'btn-close-sm btn-close text-secondary';
        closeBtn.setAttribute('type', 'button');
        closeBtn.setAttribute('data-formset-delete-navtab', '');
        closeBtn.setAttribute('data-formset-delete-button', '');
        closeBtn.setAttribute('data-formset-id', formsetId);
        closeBtn.setAttribute('aria-label', `Remove ${title} course`);
        closeBtn.setAttribute('title', `Remove ${title} course (or press Delete key)`);
        closeBtn.style.cursor = 'pointer';

        // Setup close button events
        this.setupCloseButtonEvents(closeBtn, formsetId, title);

        return closeBtn;
    }

    /**
     * Setup close button event handlers
     */
    setupCloseButtonEvents(closeBtn, formsetId, title) {
        // Keyboard support
        closeBtn.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                e.stopPropagation();
                closeBtn.click();
                this.announceToScreenReader(`${title} course removed`);
            } else if (e.key === 'Escape') {
                closeBtn.parentElement.focus();
                this.announceToScreenReader('Delete cancelled');
                e.preventDefault();
            }
        });

        // Hover feedback
        closeBtn.addEventListener('mouseenter', () => {
            this.announceToScreenReader(`Press Enter or Space to remove ${title} course`);
        });

        // Click handler
        closeBtn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            this.deleteTab(formsetId);
        });
    }

    /**
     * Delete a tab and its associated form
     */
    deleteTab(formsetId) {
        // Find the form element and trigger delete
        const formElement = document.querySelector(`[data-formset-form] input[name="${formsetId}-id"]`);
        
        if (formElement) {
            const form = formElement.closest('[data-formset-form]');
            if (form) {
                const deleteButton = form.querySelector('[data-formset-delete-button]');
                if (deleteButton) {
                    this.manualFormsetDelete(form, formsetId);
                }
            }
        } else {
            // Try alternative approach
            const allForms = document.querySelectorAll('[data-formset-form]');
            
            allForms.forEach((form) => {
                const idInput = form.querySelector('input[type="hidden"][name$="-id"]');
                if (idInput) {
                    const currentFormsetId = idInput.id.replace(/^id_/, '').replace('-id', '');
                    if (currentFormsetId === formsetId) {
                        const deleteButton = form.querySelector('[data-formset-delete-button]');
                        if (deleteButton) {
                            this.manualFormsetDelete(form, formsetId);
                        }
                    }
                }
            });
        }
    }

    /**
     * Ensure HTMX data is properly set on an element
     */
    ensureHtmxData(element) {
        if (!element || !window.htmx) {
            return;
        }

        try {
            // Ensure HTMX internal data exists
            if (!element['htmx-internal-data']) {
                element['htmx-internal-data'] = {};
            }

            // Check if HTMX is properly initialized on this element
            if (typeof htmx.isExtension === 'function' && !htmx.isExtension(element)) {
                htmx.process(element);
            }

            // Ensure the element has proper HTMX attributes
            if (!element.hasAttribute('hx-delete') && !element.hasAttribute('hx-post')) {
                // Try to find HTMX attributes from parent elements
                const parentForm = element.closest('form');
                if (parentForm && parentForm.hasAttribute('hx-post')) {
                    element.setAttribute('hx-post', parentForm.getAttribute('hx-post'));
                }
            }
        } catch (error) {
            console.warn('TabManager: Could not ensure HTMX data:', error);
        }
    }

    /**
     * Manually trigger formset deletion without HTMX
     */
    manualFormsetDelete(form, formsetId) {
        try {
            // Find the DELETE checkbox and check it
            const deleteCheckbox = form.querySelector('input[name$="-DELETE"]');
            if (deleteCheckbox) {
                deleteCheckbox.checked = true;
                deleteCheckbox.dispatchEvent(new Event('change', { bubbles: true }));
            }

            // Simply hide the form and remove UI elements
            // This avoids HTMX conflicts entirely
            form.style.display = 'none';
            form.classList.add('deleted');

            // Remove the tab
            const tabElement = document.getElementById(`nav-item_${formsetId}`);
            if (tabElement) {
                tabElement.remove();
            }

            // Remove the tab pane
            const tabPane = document.getElementById(`nav-pane_${formsetId}`);
            if (tabPane) {
                tabPane.remove();
            }

            // Update formset count if needed
            this.updateFormsetCount();
        } catch (error) {
            console.error('TabManager: Error in manual formset deletion:', error);
        }
    }

    /**
     * Update formset count after deletion
     */
    updateFormsetCount() {
        try {
            // Scope counting to this formset only
            if (!this.formset) return;
            const prefix = this.formset.getAttribute('data-formset-prefix');
            const totalFormsInput = this.formset.querySelector(`input[name="${prefix}-TOTAL_FORMS"]`) || this.formset.querySelector('input[name$="-TOTAL_FORMS"]');
            if (totalFormsInput) {
                const visibleForms = this.formset.querySelectorAll('[data-formset-form]:not(.deleted)').length;
                totalFormsInput.value = visibleForms;
            }
        } catch (error) {
            console.warn('TabManager: Could not update formset count:', error);
        }
    }

    /**
     * Trigger HTMX form submission manually
     */
    triggerHtmxFormSubmission(form, method = 'POST') {
        try {
            if (!window.htmx) {
                return;
            }

            // Create a temporary button to trigger HTMX
            const tempButton = document.createElement('button');
            tempButton.type = 'submit';
            tempButton.style.display = 'none';
            
            // Copy HTMX attributes from form to button
            const htmxAttributes = ['hx-post', 'hx-delete', 'hx-put', 'hx-patch', 'hx-target', 'hx-swap', 'hx-trigger'];
            htmxAttributes.forEach(attr => {
                if (form.hasAttribute(attr)) {
                    tempButton.setAttribute(attr, form.getAttribute(attr));
                }
            });

            // Add button to form temporarily
            form.appendChild(tempButton);
            
            // Trigger the submission
            tempButton.click();
            
            // Remove the temporary button
            form.removeChild(tempButton);
        } catch (error) {
            console.error('TabManager: Error triggering HTMX form submission:', error);
        }
    }

    /**
     * Create a new tab pane
     */
    addTabPane(formsetId, content, activate = true) {
        if (!this.tabContent) {
            return;
        }

        // Create pane
        const pane = document.createElement('div');
        pane.className = 'tab-pane fade';
        pane.id = `nav_${formsetId}`;
        pane.setAttribute('role', 'tabpanel');
        pane.setAttribute('aria-labelledby', `button_${formsetId}-tab`);
        pane.setAttribute('aria-hidden', 'true');
        pane.tabIndex = 0;

        // Append the form content
        pane.appendChild(content);
        this.tabContent.appendChild(pane);

        // Ensure form is visible and editable
        this.makeFormEditable(content);

        if (activate) {
            this.activateTab(formsetId);
        }
    }

    /**
     * Make form content visible and editable
     */
    makeFormEditable(content) {
        let form = content;
        if (!content.hasAttribute('data-formset-form')) {
            form = content.querySelector('[data-formset-form]');
        }

        if (form) {
            form.style.display = 'block';
            form.style.height = 'auto';
            form.style.overflow = 'visible';
            form.style.paddingTop = '';
            form.style.marginTop = '';
            form.style.paddingBottom = '';
            form.style.marginBottom = '';

            // Enable all form elements
            const inputs = form.querySelectorAll('input, select, textarea');
            inputs.forEach(input => {
                if (input.type !== 'hidden') {
                    input.disabled = false;
                }
            });
        }
    }

    /**
     * Re-initialize cropper for images in the form when tab is shown
     */
    reinitializeCroppers(form) {
        // Check if global cropper manager exists
        if (!window.globalCropperManager) {
            return;
        }

        // Find all images with cropper
        const images = form.querySelectorAll('img[id^="image-"]');
        images.forEach(img => {
            const $img = $(img);
            const imageId = $img.attr('id');
            const previewName = $img.attr('name') || $img.attr('data-formset-id') || '';
            const $container = $img.closest('.collapse');
            const previewSelector = $container.length ? 
                '#' + $container.attr('id') + ' .js-crop-preview' : 
                '.js-crop-preview';
            
            // Only initialize if image has valid src
            if ($img.attr('src') && $img.attr('src') !== '#') {
                // Check if cropper already exists and has saved state
                const cropperExists = $img.data('cropper') !== undefined;
                const hasSavedState = window.globalCropperManager.croppers[imageId]?.cropBoxData;
                
                if (cropperExists && hasSavedState) {
                    // Cropper exists with saved state - just restore it
                    console.log(`Cropper already exists for ${imageId}, skipping re-initialization`);
                    try {
                        const savedData = window.globalCropperManager.croppers[imageId];
                        if (savedData.canvasData) {
                            $img.cropper("setCanvasData", savedData.canvasData);
                        }
                        if (savedData.cropBoxData) {
                            $img.cropper("setCropBoxData", savedData.cropBoxData);
                        }
                    } catch (e) {
                        console.warn(`Could not restore cropper state for ${imageId}:`, e);
                    }
                } else {
                    // Initialize new cropper or re-initialize if needed
                    setTimeout(() => {
                        window.globalCropperManager.initializeCropper(
                            $img, 
                            1,      // viewMode
                            1/1,    // aspectRatio
                            200,    // minCropBoxWidth
                            200,    // minCropBoxHeight
                            previewSelector, 
                            imageId
                        );
                    }, 100);
                }
            }
        });
    }

    /**
     * Remove tab and its pane
     */
    removeTabAndPane(formsetId) {
        // Remove tab pane
        const tabPane = document.getElementById(`nav_${formsetId}`);
        if (tabPane) {
            tabPane.remove();
        }

        // Remove tab from nav
        const navItem = this.navTab.querySelector(`#nav-item_${formsetId}`);
        if (navItem) {
            navItem.remove();
        }
    }

    /**
     * Show/activate a specific tab pane
     */
    showTabPane(formsetId) {
        const pane = document.getElementById(`nav_${formsetId}`);
        const tabButton = document.getElementById(`button_${formsetId}-tab`);
        
        if (!pane) {
            this.announceToScreenReader(`Tab pane not found for ${formsetId}`, 'assertive');
            return;
        }
        
        // Save cropper state from currently active pane before switching
        const currentActivePane = this.tabContent?.querySelector('.tab-pane.active');
        if (currentActivePane && window.globalCropperManager) {
            window.globalCropperManager.saveCroppersInContainer(currentActivePane);
        }
        
        // Show the pane
        pane.classList.add('active', 'show');
        pane.setAttribute('aria-hidden', 'false');
        pane.setAttribute('tabindex', '0');
        
        // Set focus and announce
        if (tabButton) {
            this.setTabFocus(tabButton);
            this.announceToScreenReader('Loading tab content');
        }
        
        // Ensure form is visible and editable
        let form = pane.querySelector('[data-formset-form]');
        if (!form) {
            const paneContent = pane.firstElementChild;
            if (paneContent && paneContent.hasAttribute('data-formset-form')) {
                form = paneContent;
            }
        }
        
        if (form) {
            this.makeFormEditable(form);
            form.classList.add('fade-in');
            
            // Re-initialize cropper for any images in this form
            this.reinitializeCroppers(form);
            
            // Focus first input
            const firstInput = form.querySelector('input:not([type="hidden"]), select, textarea');
            if (firstInput) {
                setTimeout(() => {
                    firstInput.focus();
                }, 100);
            }
            
            this.announceToScreenReader('Tab content loaded');
        } else {
            this.announceToScreenReader('Form not found in tab pane', 'assertive');
        }
    }

    /**
     * Activate a tab (show it and mark button as active)
     */
    activateTab(formsetId) {
        // Remove active class from all tabs
        this.navTab.querySelectorAll('.nav-link').forEach(btn => btn.classList.remove('active'));
        
        // Add active class to clicked tab
        const tabButton = document.getElementById(`button_${formsetId}-tab`);
        if (tabButton) {
            tabButton.classList.add('active');
        }

        // Hide all panes
        if (this.tabContent) {
            this.tabContent.querySelectorAll('.tab-pane').forEach(pane => {
                pane.classList.remove('active', 'show');
                pane.setAttribute('aria-hidden', 'true');
            });
        }

        // Show the clicked pane
        this.showTabPane(formsetId);
    }

    /**
     * Handle tab click events
     */
    handleTabClick(e) {
        const addBtn = e.target.closest('[data-formset-add]');
        if (addBtn) {
            return; // Let add button work as-is
        }
        
        if (e.target.closest('[data-formset-delete-navtab]')) {
            return; // Ignore clicks on close icon
        }

        const tabButton = e.target.closest('.nav-link');
        if (!tabButton) return;
        
        const navItem = tabButton.closest('.nav-item');
        if (!navItem || !navItem.id.startsWith('nav-item_')) return;
        
        e.preventDefault();
        const formsetId = navItem.id.replace('nav-item_', '');
        this.activateTab(formsetId);
    }

    /**
     * Handle form deletion events
     */
    handleFormDeleted(e) {
        const deletedForm = e.target;
        const formsetId = this.getFormsetId(deletedForm);
        
        if (formsetId) {
            this.removeTabAndPane(formsetId);
        }
    }

    /**
     * Handle form addition events
     */
    handleFormAdded(e) {
        const newForm = e.target;
        const formsetId = this.getFormsetId(newForm);
        let title = 'New Course';
        
        const select = newForm.querySelector('.form-select');
        if (select) {
            title = select.selectedOptions[0]?.textContent || title;
        }

        this.addTab(formsetId, title, true);
        this.addTabPane(formsetId, newForm, true);
    }

    /**
     * Handle form input events for title updates
     */
    handleFormInput(e) {
        // No longer update tab title based on course_name input
        // Tab title is now based only on course_type
        return;
    }

    /**
     * Handle form change events for title updates
     */
    handleFormChange(e) {
        const formDiv = e.target.closest('[data-formset-form]');
        if (!formDiv) return;
        
        if (e.target.matches('select[name$="-course_type"]')) {
            this.updateTabTitleFromForm(formDiv);
        }
    }

    /**
     * Update tab title from form field values
     * Tab title shows course type only, not course name
     */
    updateTabTitleFromForm(formDiv) {
        const formsetId = this.getFormsetId(formDiv);
        if (!formsetId) return;
        
        const navBtn = document.getElementById(`button_${formsetId}-tab`);
        if (!navBtn) return;
        
        const titleEl = navBtn.querySelector('.tab-title');
        if (!titleEl) return;
        
        // Only use course_type for tab title, not course_name
        const typeSelect = formDiv.querySelector('select[name$="-course_type"]');
        const candidate = (typeSelect && typeSelect.selectedOptions[0]?.textContent) || 
                         titleEl.textContent;
        
        titleEl.textContent = candidate;
    }

    /**
     * Initialize tabs for existing forms
     */
    initializeExistingTabs() {
        const fsForms = this.formset.querySelectorAll('[data-formset-form]');
        
        if (fsForms.length === 0) {
            // No forms, trigger add form
            this.triggerAddForm();
            return;
        }

        // Build tabs for existing forms
        fsForms.forEach((form, idx) => {
            const formsetId = this.getFormsetId(form);
            let title = 'Course ' + (idx + 1);
            
            const select = form.querySelector('.form-select');
            if (select) {
                title = select.selectedOptions[0]?.textContent || title;
            }

            // Remove form from its parent
            form.parentNode.removeChild(form);

            // Create tab and pane
            this.addTab(formsetId, title, false);
            this.addTabPane(formsetId, form, false);
        });
    }

    /**
     * Trigger add form functionality
     */
    triggerAddForm() {
        $(document).ready(() => {
            const fsInstance = $('#formset').data('formset');
            if (fsInstance && typeof fsInstance.addForm === 'function') {
                fsInstance.addForm();
            } else {
                setTimeout(() => {
                    const retryInstance = $('#formset').data('formset');
                    if (retryInstance && typeof retryInstance.addForm === 'function') {
                        retryInstance.addForm();
                    }
                }, 200);
            }
        });
    }
}

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = TabManager;
} else if (typeof window !== 'undefined') {
    window.TabManager = TabManager;
}

} // End of if (typeof TabManager === 'undefined')
