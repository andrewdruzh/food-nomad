document.addEventListener('DOMContentLoaded', function() {
    // // console.log('create_menu_wizard.js loaded');
    
    // Mobile detection and responsive utilities
    const isMobile = window.innerWidth <= 768;
    const isTablet = window.innerWidth > 768 && window.innerWidth <= 1024;
    
    // Responsive utility functions
    function getResponsiveClasses() {
        return {
            tabButton: isMobile ? 'btn btn-sm' : 'nav-link',
            tabContainer: isMobile ? 'd-flex flex-wrap gap-1' : 'nav nav-tabs'
        };
    }
    
    // Touch-friendly drag and drop configuration
    const sortableConfig = {
        animation: 150,
        ghostClass: 'sortable-ghost',
        chosenClass: 'sortable-chosen',
        dragClass: 'sortable-drag',
        touchStartThreshold: isMobile ? 5 : 3,
        forceFallback: isMobile, // Use fallback for mobile for better touch support
        fallbackClass: 'sortable-fallback',
        fallbackOnBody: true,
        swapThreshold: 0.65
    };
    
    // Enhanced accessibility utilities
    function announceToScreenReader(message, priority = 'polite') {
        const announcements = document.getElementById('tab-announcements');
        if (announcements) {
            announcements.setAttribute('aria-live', priority);
            announcements.textContent = message;
            // Clear after announcement
            setTimeout(() => {
                announcements.textContent = '';
            }, 2000);
        }
    }
    
    function setTabFocus(tabElement) {
        if (tabElement) {
            tabElement.focus();
            const tabTitle = tabElement.querySelector('.tab-title')?.textContent || tabElement.textContent.trim();
            announceToScreenReader(`Switched to ${tabTitle} tab`);
            
            // Update aria-selected for all tabs
            const allTabs = document.querySelectorAll('[role="tab"]');
            allTabs.forEach(tab => {
                tab.setAttribute('aria-selected', tab === tabElement ? 'true' : 'false');
            });
        }
    }
    
    function announceError(message) {
        announceToScreenReader(`Error: ${message}`, 'assertive');
    }
    
    function announceSuccess(message) {
        announceToScreenReader(`Success: ${message}`, 'polite');
    }
    
    function announceLoading(message) {
        announceToScreenReader(`${message}...`, 'polite');
    }
    
    // Scope everything to #formset
    const formset = document.getElementById('formset');
    if (!formset) {
        // // console.log('Formset not found!');
        return;
    }
    // // console.log('Formset found');
    // // console.log('Formset parent element:', formset.parentElement);
    // // console.log('Formset is visible:', formset.offsetParent !== null);

    const navTab = formset.querySelector('#nav-tab');
    const tabContent = formset.querySelector('#nav-tabContent');
    const fsForms = formset.querySelectorAll('[data-formset-form]');
    
    // Try alternative selectors if not found
    if (!navTab) {
        // // console.log('navTab not found with #nav-tab, trying alternatives...');
        const altNavTab = formset.querySelector('.nav-tabs');
        // // console.log('Alternative navTab found:', !!altNavTab);
    }
    
    if (!tabContent) {
        // // console.log('tabContent not found with #nav-tabContent, trying alternatives...');
        const altTabContent = formset.querySelector('.tab-content');
        // // console.log('Alternative tabContent found:', !!altTabContent);
    }
    
    // Initial diagnostics (commented out for production)
    // // console.log('=== Initial Diagnostics ===');
    // // console.log('navTab found:', !!navTab);
    // // console.log('tabContent found:', !!tabContent);
    // // console.log('fsForms count:', fsForms.length);

    // Debugging
    document.getElementById('formset').addEventListener('formAddedJS', function(event) {
        // // console.log('Form added event received');
    });

    document.getElementById('formset').addEventListener('formDeletedJS', function(event) {
        // // console.log('Form deleted event received');
        // // console.log('Event target:', event.target);
        
        // Get the formset ID from the deleted form element
        const deletedForm = event.target;
        const formsetId = getFormsetId(deletedForm);
        // // console.log('Deleted formsetId:', formsetId);
        
        if (formsetId) {
            // Remove the corresponding tab and pane
            // // console.log('Removing tab and pane for formsetId:', formsetId);
            removeTabAndPane(formsetId);
        } else {
            // // console.log('Could not determine formsetId from deleted form');
        }
        
        updateOrderInputs();
    });

    function getFormsetId(form) {
        // Will find your <input type="hidden" name="courses-0-id" ...>
        const idInput = form.querySelector('input[type="hidden"][name$="-id"]');
        // // console.log('getFormsetId - form:', form);
        // // console.log('getFormsetId - idInput:', idInput);
        if (idInput) {
            // // console.log('getFormsetId - idInput.id:', idInput.id);
        }
        // idInput.id === "id_courses-0-id"
        const result = idInput ? idInput.id.replace(/^id_/, '').replace('-id', '') : '';
        // // console.log('getFormsetId - result:', result);
        return result;
    }

    // Function to add a tab for a formset
    function addTab(formsetId, title, activate = true) {
        // // console.log('addTab called for:', formsetId, 'title:', title);
        // Skip if navTab not found or tab already exists
        if (!navTab || document.getElementById(`nav-item_${formsetId}`)) {
            // // console.log('addTab skipped - navTab not found or tab already exists');
            return;
        }

        const responsiveClasses = getResponsiveClasses();
        
        // 1. LI: position-relative with responsive classes
        const navItem = document.createElement('li');
        navItem.className = isMobile ? 'nav-item position-relative flex-shrink-0' : 'nav-item position-relative';
        navItem.id = `nav-item_${formsetId}`;
        navItem.setAttribute('role', 'presentation');
        navItem.setAttribute('draggable', 'false');

        // 2. Tab button: position-relative, responsive styling
        const button = document.createElement('button');
        button.className = isMobile ? 'btn btn-outline-secondary btn-sm position-relative' : 'nav-link position-relative pe-4';
        button.type = 'button';
        button.id = `button_${formsetId}-tab`;
        // We open content in a modal, so no Bootstrap tab toggle here
        button.setAttribute('role', 'tab');
        button.setAttribute('aria-controls', `nav_${formsetId}`);
        button.setAttribute('aria-label', `Course: ${title}`);
        
        // Enhanced keyboard navigation support
        button.addEventListener('keydown', function(e) {
            if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                button.click();
                announceToScreenReader('Tab activated');
            } else if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
                // Tab navigation with arrow keys
                const tabs = Array.from(navTab.querySelectorAll('.nav-link:not([aria-current="add-form"])'));
                const currentIndex = tabs.indexOf(button);
                let nextIndex;
                
                if (e.key === 'ArrowLeft') {
                    nextIndex = currentIndex > 0 ? currentIndex - 1 : tabs.length - 1;
                } else {
                    nextIndex = currentIndex < tabs.length - 1 ? currentIndex + 1 : 0;
                }
                
                if (tabs[nextIndex]) {
                    tabs[nextIndex].focus();
                    announceToScreenReader(`Navigated to ${tabs[nextIndex].textContent.trim()} tab`);
                }
                e.preventDefault();
            } else if (e.key === 'Home') {
                // Jump to first tab
                const firstTab = navTab.querySelector('.nav-link:not([aria-current="add-form"])');
                if (firstTab) {
                    firstTab.focus();
                    announceToScreenReader('Jumped to first tab');
                }
                e.preventDefault();
            } else if (e.key === 'End') {
                // Jump to last tab
                const tabs = Array.from(navTab.querySelectorAll('.nav-link:not([aria-current="add-form"])'));
                const lastTab = tabs[tabs.length - 1];
                if (lastTab) {
                    lastTab.focus();
                    announceToScreenReader('Jumped to last tab');
                }
                e.preventDefault();
            } else if (e.key === 'Delete' || e.key === 'Backspace') {
                // Delete tab with keyboard
                const closeBtn = button.querySelector('.btn-close-sm');
                if (closeBtn) {
                    closeBtn.click();
                    announceToScreenReader('Tab deleted');
                }
                e.preventDefault();
            }
        });

    const spanTitle = document.createElement('span');
    spanTitle.className = 'tab-title';
    spanTitle.textContent = title;
    button.appendChild(spanTitle);

        // 3. Enhanced "X" badge/button with improved accessibility
        const closeBtn = document.createElement('button');
        closeBtn.className = 'btn-close-sm btn-close text-secondary';
        closeBtn.setAttribute('type', 'button');
        closeBtn.setAttribute('data-formset-delete-navtab', '');
        closeBtn.setAttribute('data-formset-delete-button', '');
        closeBtn.setAttribute('data-formset-id', formsetId);
        closeBtn.setAttribute('aria-label', `Remove ${title} course`);
        closeBtn.setAttribute('title', `Remove ${title} course (or press Delete key)`);
        closeBtn.style.cursor = 'pointer';
        
        // Enhanced keyboard support for close button
        closeBtn.addEventListener('keydown', function(e) {
            if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                e.stopPropagation();
                closeBtn.click();
                announceToScreenReader(`${title} course removed`);
            } else if (e.key === 'Escape') {
                // Return focus to parent tab
                button.focus();
                announceToScreenReader('Delete cancelled');
                e.preventDefault();
            }
        });
        
        // Add hover and focus states
        closeBtn.addEventListener('mouseenter', function() {
            announceToScreenReader(`Press Enter or Space to remove ${title} course`);
        });
        
        // Add click handler for close button
        closeBtn.addEventListener('click', function(e) {
            // // console.log('Close button clicked for formsetId:', formsetId);
            e.preventDefault();
            e.stopPropagation();
            
            // Find the form element and trigger delete
            // // console.log('Looking for form with formsetId:', formsetId);
            const formElement = document.querySelector(`[data-formset-form] input[name="${formsetId}-id"]`);
            // // console.log('Found formElement:', formElement);
            
            if (formElement) {
                const form = formElement.closest('[data-formset-form]');
                // // console.log('Found form:', form);
                
                if (form) {
                    // Trigger the delete button
                    const deleteButton = form.querySelector('[data-formset-delete-button]');
                    // // console.log('Found deleteButton:', deleteButton);
                    
                    if (deleteButton) {
                        // // console.log('Triggering delete button');
                        deleteButton.click();
                    } else {
                        // // console.log('Delete button not found in form');
                    }
                } else {
                    // // console.log('Form not found');
                }
            } else {
                // // console.log('FormElement not found for formsetId:', formsetId);
                // Try alternative approach - look for any form with this formsetId
                const allForms = document.querySelectorAll('[data-formset-form]');
                // // console.log('All forms found:', allForms.length);
                allForms.forEach((form, index) => {
                    const idInput = form.querySelector('input[type="hidden"][name$="-id"]');
                    if (idInput) {
                        const currentFormsetId = idInput.id.replace(/^id_/, '').replace('-id', '');
                        // // console.log(`Form ${index} has formsetId:`, currentFormsetId);
                        if (currentFormsetId === formsetId) {
                            // // console.log('Found matching form, triggering delete');
                            const deleteButton = form.querySelector('[data-formset-delete-button]');
                            if (deleteButton) {
                                deleteButton.click();
                            }
                        }
                    }
                });
            }
        });

        // Insert the badge into the button
        button.appendChild(closeBtn);
        navItem.appendChild(button);

        // Insert before the add button
        const addBtnLi = navTab.querySelector('#add-formset');
        navTab.insertBefore(navItem, addBtnLi);

        if (activate) {
            // Don't auto-activate new tabs, let user click to activate
            // // console.log('Tab created but not auto-activated');
        }
    }

    // Function to add a tab pane
    function addTabPane(formsetId, content, activate = true) {
        // // console.log('addTabPane called for:', formsetId, 'tabContent exists:', !!tabContent);
        if (!tabContent) {
            // // console.log('tabContent not found!');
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

        // Append the actual form
        pane.appendChild(content);
        tabContent.appendChild(pane);
        
        // // console.log('Pane created with ID:', pane.id);
        
        // Ensure form is visible and editable
        // // console.log('Content element:', content);
        // // console.log('Content tagName:', content.tagName);
        // // console.log('Content has data-formset-form:', content.hasAttribute('data-formset-form'));
        
        // Check if content itself is the form
        let form = content;
        if (!content.hasAttribute('data-formset-form')) {
            // Try to find form inside content
            form = content.querySelector('[data-formset-form]');
        }
        
        if (form) {
            // // console.log('Form found, making it visible and editable');
            form.style.display = 'block';
            // Remove height restrictions and overflow hidden that might hide the form
            form.style.height = 'auto';
            form.style.overflow = 'visible';
            form.style.paddingTop = '';
            form.style.marginTop = '';
            form.style.paddingBottom = '';
            form.style.marginBottom = '';
            // Make sure all form elements are enabled
            const inputs = form.querySelectorAll('input, select, textarea');
            inputs.forEach(input => {
                if (input.type !== 'hidden') {
                    input.disabled = false;
                }
            });
            // // console.log('Form enabled in pane, inputs count:', inputs.length);
        } else {
            // // console.log('No form found in content for:', formsetId);
            // // console.log('Content HTML:', content.outerHTML.substring(0, 500));
        }
        
        if (activate) {
            // Don't auto-activate new panes, let user click to activate
            // // console.log('Pane created but not auto-activated');
        }
    }

    function removeTabAndPane(formsetId) {
        // // console.log('removeTabAndPane called for:', formsetId);
        
        // 1. Remove the tab pane from DOM
        const tabPane = document.getElementById(`nav_${formsetId}`);
        if (tabPane) {
            // // console.log('Removing tab pane:', tabPane.id);
            tabPane.remove();
        } else {
            // // console.log('Tab pane not found for:', formsetId);
        }

        // 2. Remove the tab from the nav (delete the <li>)
        const navTab = document.getElementById('nav-tab');
        const navItem = navTab ? navTab.querySelector(`#nav-item_${formsetId}`) : null;
        if (navItem) {
            // // console.log('Removing nav item:', navItem.id);
            navItem.remove();
        } else {
            // // console.log('Nav item not found for:', formsetId);
        }
    }

    // ---------- INDEPENDENT TABS WITH EDITABLE CONTENT ----------
    // Each tab will be independent and show/hide its content directly
    
    function showTabPane(formsetId) {
        const pane = document.getElementById(`nav_${formsetId}`);
        const tabButton = document.getElementById(`button_${formsetId}-tab`);
        
        if (!pane) {
            announceError(`Tab pane not found for ${formsetId}`);
            return;
        }
        
        // Show the pane with enhanced accessibility
        pane.classList.add('active', 'show');
        pane.setAttribute('aria-hidden', 'false');
        pane.setAttribute('tabindex', '0');
        
        // Set focus and announce with enhanced feedback
        if (tabButton) {
            setTabFocus(tabButton);
            announceLoading('Loading tab content');
        }
        
        // Ensure the form is visible and editable with improved styling
        let form = pane.querySelector('[data-formset-form]');
        
        // If no form found, check if the pane content itself is the form
        if (!form) {
            const paneContent = pane.firstElementChild;
            if (paneContent && paneContent.hasAttribute('data-formset-form')) {
                form = paneContent;
            }
        }
        
        if (form) {
            // Enhanced form visibility
            form.style.display = 'block';
            form.style.height = 'auto';
            form.style.overflow = 'visible';
            form.style.paddingTop = '';
            form.style.marginTop = '';
            form.style.paddingBottom = '';
            form.style.marginBottom = '';
            
            // Add loading class for smooth transition
            form.classList.add('fade-in');
            
            // Make sure all form elements are enabled and accessible
            const inputs = form.querySelectorAll('input, select, textarea');
            inputs.forEach(input => {
                if (input.type !== 'hidden') {
                    input.disabled = false;
                    input.setAttribute('aria-disabled', 'false');
                }
            });
            
            // Focus first input for better UX
            const firstInput = form.querySelector('input:not([type="hidden"]), select, textarea');
            if (firstInput) {
                setTimeout(() => {
                    firstInput.focus();
                }, 100);
            }
            
            announceSuccess('Tab content loaded');
        } else {
            announceError('Form not found in tab pane');
        }
        
        // Update tab panel aria attributes
        pane.setAttribute('aria-labelledby', `button_${formsetId}-tab`);
    }

    // Add click event listener only if navTab exists
    if (navTab) {
        // // console.log('Adding click event listener to navTab');
        navTab.addEventListener('click', function(e) {
            // // console.log('Click event triggered on navTab');
            // // console.log('Click target:', e.target);
            // // console.log('Click currentTarget:', e.currentTarget);
            
            const addBtn = e.target.closest('[data-formset-add]');
            if (addBtn) {
                // // console.log('Add button clicked, ignoring');
                return; // Let the add button work as-is
            }
            
            if (e.target.closest('[data-formset-delete-navtab]')) {
                // // console.log('Delete button clicked, ignoring');
                return; // Ignore clicks on the close icon
            }

            const tabButton = e.target.closest('.nav-link');
            // // console.log('Tab button found:', !!tabButton);
            if (!tabButton) return;
            
            const navItem = tabButton.closest('.nav-item');
            // // console.log('Nav item found:', !!navItem, navItem ? navItem.id : 'none');
            if (!navItem || !navItem.id.startsWith('nav-item_')) return;
            
            e.preventDefault();
            const formsetId = navItem.id.replace('nav-item_', '');

            // // console.log('Tab clicked:', formsetId); // Debug log

            // Close all other tabs first, then open the clicked one
            navTab.querySelectorAll('.nav-link').forEach(btn => btn.classList.remove('active'));
            tabButton.classList.add('active');

            // Hide all panes first
            if (tabContent) {
                tabContent.querySelectorAll('.tab-pane').forEach(pane => {
                    pane.classList.remove('active', 'show');
                    pane.setAttribute('aria-hidden', 'true');
                });
            }

            // Show only the clicked pane
            showTabPane(formsetId);
        });
    } else {
        // // console.log('navTab not found, trying alternative approach...');
        // Try to find navTab by class instead of ID
        const altNavTab = document.querySelector('.nav-tabs');
        if (altNavTab) {
            // // console.log('Found navTab by class, adding click listener');
            altNavTab.addEventListener('click', function(e) {
            // // console.log('Click event triggered on altNavTab');
            // // console.log('Click target:', e.target);
                
                const addBtn = e.target.closest('[data-formset-add]');
                if (addBtn) {
                    // // console.log('Add button clicked, ignoring');
                    return;
                }
                
                if (e.target.closest('[data-formset-delete-navtab]')) {
                    // // console.log('Delete button clicked, ignoring');
                    return;
                }

                const tabButton = e.target.closest('.nav-link');
                // // console.log('Tab button found:', !!tabButton);
                if (!tabButton) return;
                
                const navItem = tabButton.closest('.nav-item');
                // // console.log('Nav item found:', !!navItem, navItem ? navItem.id : 'none');
                if (!navItem || !navItem.id.startsWith('nav-item_')) return;
                
                e.preventDefault();
                const formsetId = navItem.id.replace('nav-item_', '');
                // // console.log('Tab clicked:', formsetId);

                // Close all other tabs first, then open the clicked one
                altNavTab.querySelectorAll('.nav-link').forEach(btn => btn.classList.remove('active'));
                tabButton.classList.add('active');

                // Hide all panes first
                if (tabContent) {
                    tabContent.querySelectorAll('.tab-pane').forEach(pane => {
                        pane.classList.remove('active', 'show');
                        pane.setAttribute('aria-hidden', 'true');
                    });
                }

                // Show only the clicked pane
                showTabPane(formsetId);
            });
        } else {
            // // console.log('navTab not found by class either');
        }
    }

    // Handle delete button clicks
    if (navTab) {
        navTab.addEventListener('click', function(e) {
            const closeBtn = e.target.closest('[data-formset-delete-navtab]');
            if (!closeBtn) return;
            const formsetId = closeBtn.getAttribute('data-formset-id');
            if (!formsetId) return;
            const tabPane = document.getElementById(`nav_${formsetId}`);
            if (!tabPane) return;
            const formDiv = tabPane.querySelector('[data-formset-form]');
            if (!formDiv) return;
            const deleteBtn = formDiv.querySelector('[data-formset-delete-button]');
            if (!deleteBtn) return;

            // Confirm with user
            const t = (k, d) => (window.I18N && window.I18N[k]) || d;
            Swal.fire({
                title: t('removeCourseTitle', 'Remove course from menu?'),
                html: t('removeCourseHtml', 'This will <strong>remove</strong> this course from your menu.<br> Do you want to proceed?'),
                icon: "warning",
                animation: true,
                showCancelButton: true,
                confirmButtonText: t('confirm', 'Confirm'),
                cancelButtonText: t('cancel', 'Cancel'),
                customClass: {
                    popup: 'card',
                    confirmButton: 'btn btn-primary text-third',
                    cancelButton: 'btn btn-outline-secondary',
                    htmlContainer: 'mb-2'
                },
            }).then((result) => {
                if (result.isConfirmed) {
                    // Mark as deleted (Django formset-js-improved handles the data!)
                    deleteBtn.dispatchEvent(new MouseEvent('click', { bubbles: true }));
                    // Remove tab, hide pane
                    removeTabAndPane(formsetId);
                    updateOrderInputs();
                }
            });
            e.preventDefault();
        });
    }

    // Also react when the hidden DELETE checkbox flips (covers non-tab delete flows)
    formset.addEventListener('change', function(e){
        const cb = e.target;
        if (!cb || cb.type !== 'checkbox') return;
        if (!/\-DELETE$/.test(cb.name)) return;
        if (!cb.checked) return;
        const formDiv = cb.closest('[data-formset-form]');
        if (!formDiv) return;
        const formsetId = getFormsetId(formDiv);
        if (!formsetId) return;
        removeTabAndPane(formsetId);
        updateOrderInputs();
    });

    // ---------- DRAG & DROP ORDERING (SortableJS) ----------
    function getNavItems() {
        return Array.from(navTab.querySelectorAll('.nav-item'))
            .filter(li => li.id && li.id !== 'add-formset');
    }

    function updateOrderInputs() {
        const items = getNavItems();
        // // console.log('Updating order inputs for', items.length, 'items');
        items.forEach((li, index) => {
            const formsetId = li.id.replace('nav-item_', '');
            const pane = document.getElementById(`nav_${formsetId}`);
            const formDiv = pane ? pane.querySelector('[data-formset-form]') : null;
            const orderInput = formDiv ? formDiv.querySelector('input[name$="-ORDER"]') : null;
            if (orderInput) {
                const newOrder = index + 1; // Django formset order is 1-based
                orderInput.value = newOrder;
                // // console.log(`Updated ${formsetId} order to ${newOrder}`);
            } else {
                // // console.log(`Order input not found for ${formsetId}`);
            }
        });
    }

    // Initialize Sortable on #nav-tab with responsive configuration
    if (window.Sortable && navTab) {
        // // console.log('Initializing Sortable on navTab');
        Sortable.create(navTab, {
            ...sortableConfig,
            draggable: '.nav-item',
            filter: '#add-formset',
            handle: isMobile ? '.tab-title' : undefined, // Use title as handle on mobile
            onMove: function(evt) {
                // Prevent dragging the add button
                return !(evt.related && evt.related.id === 'add-formset');
            },
            onStart: function(evt) {
                // Add visual feedback for touch devices
                if (isMobile) {
                    evt.item.style.transform = 'scale(1.05)';
                    evt.item.style.boxShadow = '0 4px 8px rgba(0,0,0,0.2)';
                }
            },
            onEnd: function(evt) {
                // // console.log('Sortable onEnd triggered');
                // Reset visual feedback
                if (isMobile && evt.item) {
                    evt.item.style.transform = '';
                    evt.item.style.boxShadow = '';
                }
                // Ensure the add button remains last
                const addBtn = navTab.querySelector('#add-formset');
                if (addBtn) navTab.appendChild(addBtn);
                updateOrderInputs();
            }
        });
    } else {
        // // console.log('Sortable not available or navTab not found');
    }

    // ---------- SYNC TAB TITLES FROM FORM FIELDS ----------
    function updateTabTitleFromForm(formDiv) {
        const formsetId = getFormsetId(formDiv);
        if (!formsetId) return;
        const navBtn = document.getElementById(`button_${formsetId}-tab`);
        if (!navBtn) return;
        const titleEl = navBtn.querySelector('.tab-title');
        if (!titleEl) return;
        const nameInput = formDiv.querySelector('input[name$="-course_name"]');
        const typeSelect = formDiv.querySelector('select[name$="-course_type"]');
        const candidate = (nameInput && nameInput.value.trim()) || (typeSelect && typeSelect.selectedOptions[0]?.textContent) || titleEl.textContent;
        titleEl.textContent = candidate;
    }

    formset.addEventListener('input', function(ev) {
        const formDiv = ev.target.closest('[data-formset-form]');
        if (!formDiv) return;
        if (ev.target.matches('input[name$="-course_name"]')) {
            updateTabTitleFromForm(formDiv);
        }
    });
    formset.addEventListener('change', function(ev) {
        const formDiv = ev.target.closest('[data-formset-form]');
        if (!formDiv) return;
        if (ev.target.matches('select[name$="-course_type"]')) {
            updateTabTitleFromForm(formDiv);
        }
    });

    // ---------- INITIAL PAGE LOAD ----------
    if (fsForms.length === 0) {
        // No forms at all, trigger add form (simulate click)
        $(document).ready(function() {
            const fsInstance = $('#formset').data('formset');
            if (fsInstance && typeof fsInstance.addForm === 'function') {
                fsInstance.addForm();
                // // console.log('addForm() called directly via jQuery ready');
            } else {
                // console.warn('Formset instance not ready at document ready. Retrying in 200ms...');
                setTimeout(() => {
                  const retryInstance = $('#formset').data('formset');
                  if (retryInstance && typeof retryInstance.addForm === 'function') {
                    retryInstance.addForm();
                    // // console.log('addForm() called successfully after retry');
                  } else {
                        // console.error('Failed to call addForm after retry.');
                        }
                }, 200);
            }
        });

    } else {
        // Build tabs for each existing form
        // // console.log('Found existing forms:', fsForms.length);
        let firstInvalidIdx = -1;
        fsForms.forEach((form, idx) => {
            const formsetId = getFormsetId(form);
            // // console.log('Processing form:', formsetId);
            let title = 'Course ' + (idx + 1);
            const select = form.querySelector('.form-select');
            if (select) title = select.selectedOptions[0]?.textContent || title;
            const error = form.querySelector('.is-invalid') !== null;
            if (error && firstInvalidIdx === -1) firstInvalidIdx = idx;

            // Remove the form from its parent in DOM
            form.parentNode.removeChild(form);

            // Create .tab-pane, append the form
            addTab(formsetId, title, false, error);
            addTabPane(formsetId, form, false);
            
            // Ensure the form is properly displayed
            const formElement = form.querySelector('[data-formset-form]');
            if (formElement) {
                formElement.style.display = 'block';
                // Remove height restrictions and overflow hidden that might hide the form
                formElement.style.height = 'auto';
                formElement.style.overflow = 'visible';
                formElement.style.paddingTop = '';
                formElement.style.marginTop = '';
                formElement.style.paddingBottom = '';
                formElement.style.marginBottom = '';
            }
            
            // // console.log('Tab created for:', formsetId, 'title:', title);
        });

        updateOrderInputs();
    }
    
    formset.addEventListener('formAddedJS', function(event) {
        // // console.log('formAddedJS event received');
        // Clones forms on ''formAddedJS' event
        const newForm = event.target;
        // // console.log('New form element:', newForm);
        // // console.log('New form tagName:', newForm.tagName);
        // // console.log('New form className:', newForm.className);
        // // console.log('New form has data-formset-form:', newForm.hasAttribute('data-formset-form'));
        
        const formsetId = getFormsetId(newForm);
        // // console.log('FormsetId for new form:', formsetId);
        let title = 'New Course';
        const select = newForm.querySelector('.form-select');
        if (select) title = select.selectedOptions[0]?.textContent || title;

        addTab(formsetId, title, true);
        addTabPane(formsetId, newForm, true);
        updateOrderInputs();
        // // console.log('Order inputs updated after adding new form');
        
        // Ensure the new form is properly displayed and editable
        const formElement = newForm.querySelector('[data-formset-form]');
        // // console.log('Form element found in new form:', !!formElement);
        if (formElement) {
            formElement.style.display = 'block';
            // Remove height restrictions and overflow hidden that might hide the form
            formElement.style.height = 'auto';
            formElement.style.overflow = 'visible';
            formElement.style.paddingTop = '';
            formElement.style.marginTop = '';
            formElement.style.paddingBottom = '';
            formElement.style.marginBottom = '';
        } else {
            // If newForm itself is the form (has data-formset-form attribute)
            if (newForm.hasAttribute('data-formset-form')) {
                newForm.style.display = 'block';
                newForm.style.height = 'auto';
                newForm.style.overflow = 'visible';
                newForm.style.paddingTop = '';
                newForm.style.marginTop = '';
                newForm.style.paddingBottom = '';
                newForm.style.marginBottom = '';
            }
        }
    });

    // ---------- SIMPLE CLIENT VALIDATION (require at least one course) ----------
    function countNonDeletedMenuItems() {
        const forms = formset ? formset.querySelectorAll('[data-formset-form]') : [];
        return Array.from(forms).filter(div => {
            const del = div.querySelector('input[name$="-DELETE"]');
            const markedDeleted = (del && del.checked) || div.hasAttribute('data-formset-form-deleted');
            return !markedDeleted;
        }).length;
    }

    function showFormsetInlineError(message) {
        if (!formset) return;
        let err = formset.querySelector('.formset-inline-error');
        if (!err) {
            err = document.createElement('div');
            err.className = 'alert alert-danger formset-inline-error mt-3';
            const nav = formset.querySelector('nav');
            if (nav && nav.nextSibling) {
                formset.insertBefore(err, nav.nextSibling);
            } else {
                formset.prepend(err);
            }
        }
        err.textContent = message;
        try { err.scrollIntoView({ behavior: 'smooth', block: 'center' }); } catch (_) {}
    }

    function clearFormsetInlineError() {
        if (!formset) return;
        const err = formset.querySelector('.formset-inline-error');
        if (err) err.remove();
    }

    function switchToCourseTab() {
        const courseTabBtn = document.getElementById('pills-course-tab');
        if (courseTabBtn) {
            courseTabBtn.click();
        }
    }

    // ---------- SUBMIT: AJAX POST then force GET reload ----------
    const menuForm = document.getElementById('menu-form');
    if (menuForm) {
        menuForm.addEventListener('submit', async function(ev) {
            ev.preventDefault();
            const submitBtn = menuForm.querySelector('button[type="submit"], .btn.btn-primary');

            // Require at least one non-deleted course form
            clearFormsetInlineError();
            if (countNonDeletedMenuItems() === 0) {
                switchToCourseTab();
                showFormsetInlineError('Please add at least one course to the menu.');
                if (submitBtn) submitBtn.disabled = false;
                return;
            }

            if (submitBtn) submitBtn.disabled = true;
            try {
                const formData = new FormData(menuForm);
                const csrfField = menuForm.querySelector('input[name="csrfmiddlewaretoken"]');
                const csrfToken = csrfField ? csrfField.value : null;
                const response = await fetch(menuForm.action || window.location.href, {
                    method: 'POST',
                    body: formData,
                    credentials: 'same-origin',
                    headers: csrfToken ? { 'X-CSRFToken': csrfToken, 'X-Requested-With': 'XMLHttpRequest' } : { 'X-Requested-With': 'XMLHttpRequest' }
                });
                if (response.ok) {
                    // Force a clean GET load to reset the form and reflect saved state
                    window.location.replace(window.location.pathname + window.location.search);
                } else {
                    // On validation errors, reload to let server render errors
                    window.location.replace(window.location.pathname + window.location.search);
                }
            } catch (e) {
                // As a fallback, still try a hard reload
                window.location.replace(window.location.pathname + window.location.search);
            } finally {
                if (submitBtn) submitBtn.disabled = false;
            }
        });
    }
});