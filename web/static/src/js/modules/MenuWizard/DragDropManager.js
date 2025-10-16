/**
 * DragDropManager - Module for managing drag and drop functionality in menu wizard
 * 
 * Features:
 * - Sortable tabs with SortableJS integration
 * - Responsive drag and drop (mobile/tablet optimized)
 * - Order input synchronization
 * - Visual feedback during drag operations
 * - Touch-friendly configuration
 * - Integration with TabManager
 */

// Prevent duplicate class declaration
if (typeof DragDropManager === 'undefined') {
class DragDropManager {
    constructor(options = {}) {
        this.navTab = options.navTab || document.getElementById('nav-tab');
        this.isMobile = window.innerWidth <= 768;
        this.isTablet = window.innerWidth > 768 && window.innerWidth <= 1024;
        this.sortableInstance = null;
        
        // Configuration for SortableJS
        this.sortableConfig = {
            animation: 150,
            ghostClass: 'sortable-ghost',
            chosenClass: 'sortable-chosen',
            dragClass: 'sortable-drag',
            touchStartThreshold: this.isMobile ? 5 : 3,
            forceFallback: this.isMobile, // Use fallback for mobile for better touch support
            fallbackClass: 'sortable-fallback',
            fallbackOnBody: true,
            swapThreshold: 0.65
        };

        this.init();
    }

    init() {
        if (!this.navTab) {
            console.warn('DragDropManager: navTab element not found');
            return;
        }

        this.initializeSortable();
    }

    /**
     * Initialize SortableJS on the navigation tabs
     */
    initializeSortable() {
        if (!window.Sortable) {
            console.warn('DragDropManager: SortableJS not available');
            return;
        }

        this.sortableInstance = Sortable.create(this.navTab, {
            ...this.sortableConfig,
            draggable: '.nav-item',
            filter: '#add-formset',
            handle: this.isMobile ? '.tab-title' : undefined, // Use title as handle on mobile
            onMove: (evt) => {
                // Prevent dragging the add button
                return !(evt.related && evt.related.id === 'add-formset');
            },
            onStart: (evt) => {
                this.handleDragStart(evt);
            },
            onEnd: (evt) => {
                this.handleDragEnd(evt);
            }
        });
    }

    /**
     * Handle drag start event
     */
    handleDragStart(evt) {
        // Add visual feedback for touch devices
        if (this.isMobile && evt.item) {
            evt.item.style.transform = 'scale(1.05)';
            evt.item.style.boxShadow = '0 4px 8px rgba(0,0,0,0.2)';
        }

        // Announce drag start for accessibility
        this.announceToScreenReader('Drag started. Use arrow keys to reorder or press Escape to cancel.');
    }

    /**
     * Handle drag end event
     */
    handleDragEnd(evt) {
        // Reset visual feedback
        if (this.isMobile && evt.item) {
            evt.item.style.transform = '';
            evt.item.style.boxShadow = '';
        }

        // Ensure the add button remains last
        const addBtn = this.navTab.querySelector('#add-formset');
        if (addBtn) {
            this.navTab.appendChild(addBtn);
        }

        // Update order inputs
        this.updateOrderInputs();

        // Announce completion
        this.announceToScreenReader('Tab order updated');
    }

    /**
     * Get all nav items (excluding add button)
     */
    getNavItems() {
        return Array.from(this.navTab.querySelectorAll('.nav-item'))
            .filter(li => li.id && li.id !== 'add-formset');
    }

    /**
     * Update order input fields based on current tab order
     */
    updateOrderInputs() {
        const items = this.getNavItems();
        
        items.forEach((li, index) => {
            const formsetId = li.id.replace('nav-item_', '');
            const pane = document.getElementById(`nav_${formsetId}`);
            const formDiv = pane ? pane.querySelector('[data-formset-form]') : null;
            const orderInput = formDiv ? formDiv.querySelector('input[name$="-ORDER"]') : null;
            
            if (orderInput) {
                const newOrder = index + 1; // Django formset order is 1-based
                orderInput.value = newOrder;
            }
        });
    }

    /**
     * Move tab to specific position
     */
    moveTabToPosition(formsetId, newPosition) {
        const navItem = this.navTab.querySelector(`#nav-item_${formsetId}`);
        if (!navItem) return;

        const items = this.getNavItems();
        const currentIndex = items.indexOf(navItem);
        
        if (currentIndex === -1) return;

        // Calculate target position
        const targetIndex = Math.max(0, Math.min(newPosition - 1, items.length - 1));
        
        if (currentIndex !== targetIndex) {
            // Remove from current position
            navItem.remove();
            
            // Insert at new position
            const addBtn = this.navTab.querySelector('#add-formset');
            const allItems = this.getNavItems();
            
            if (targetIndex >= allItems.length) {
                // Insert before add button
                this.navTab.insertBefore(navItem, addBtn);
            } else {
                // Insert at specific position
                const targetItem = allItems[targetIndex];
                this.navTab.insertBefore(navItem, targetItem);
            }
            
            this.updateOrderInputs();
        }
    }

    /**
     * Move tab up in order
     */
    moveTabUp(formsetId) {
        const navItem = this.navTab.querySelector(`#nav-item_${formsetId}`);
        if (!navItem) return;

        const items = this.getNavItems();
        const currentIndex = items.indexOf(navItem);
        
        if (currentIndex > 0) {
            const previousItem = items[currentIndex - 1];
            this.navTab.insertBefore(navItem, previousItem);
            this.updateOrderInputs();
            this.announceToScreenReader('Tab moved up');
        }
    }

    /**
     * Move tab down in order
     */
    moveTabDown(formsetId) {
        const navItem = this.navTab.querySelector(`#nav-item_${formsetId}`);
        if (!navItem) return;

        const items = this.getNavItems();
        const currentIndex = items.indexOf(navItem);
        
        if (currentIndex < items.length - 1) {
            const nextItem = items[currentIndex + 1];
            this.navTab.insertBefore(nextItem, navItem);
            this.updateOrderInputs();
            this.announceToScreenReader('Tab moved down');
        }
    }

    /**
     * Move tab to beginning
     */
    moveTabToBeginning(formsetId) {
        this.moveTabToPosition(formsetId, 1);
        this.announceToScreenReader('Tab moved to beginning');
    }

    /**
     * Move tab to end
     */
    moveTabToEnd(formsetId) {
        const items = this.getNavItems();
        this.moveTabToPosition(formsetId, items.length);
        this.announceToScreenReader('Tab moved to end');
    }

    /**
     * Enable/disable drag and drop
     */
    setEnabled(enabled) {
        if (this.sortableInstance) {
            if (enabled) {
                this.sortableInstance.option('disabled', false);
            } else {
                this.sortableInstance.option('disabled', true);
            }
        }
    }

    /**
     * Update configuration for different screen sizes
     */
    updateConfiguration() {
        const wasMobile = this.isMobile;
        this.isMobile = window.innerWidth <= 768;
        this.isTablet = window.innerWidth > 768 && window.innerWidth <= 1024;

        // Update configuration if screen size changed
        if (wasMobile !== this.isMobile && this.sortableInstance) {
            this.sortableInstance.option('forceFallback', this.isMobile);
            this.sortableInstance.option('touchStartThreshold', this.isMobile ? 5 : 3);
            this.sortableInstance.option('handle', this.isMobile ? '.tab-title' : undefined);
        }
    }

    /**
     * Get current order of tabs
     */
    getCurrentOrder() {
        const items = this.getNavItems();
        return items.map(item => item.id.replace('nav-item_', ''));
    }

    /**
     * Set tab order from array
     */
    setTabOrder(orderArray) {
        const items = this.getNavItems();
        const addBtn = this.navTab.querySelector('#add-formset');
        
        // Clear current order
        items.forEach(item => item.remove());
        
        // Reorder based on array
        orderArray.forEach(formsetId => {
            const navItem = document.getElementById(`nav-item_${formsetId}`);
            if (navItem) {
                this.navTab.insertBefore(navItem, addBtn);
            }
        });
        
        this.updateOrderInputs();
    }

    /**
     * Add keyboard shortcuts for reordering
     */
    setupKeyboardShortcuts() {
        document.addEventListener('keydown', (e) => {
            // Only handle shortcuts when a tab is focused
            const activeTab = document.activeElement;
            if (!activeTab || !activeTab.closest('.nav-item')) return;

            const navItem = activeTab.closest('.nav-item');
            const formsetId = navItem.id.replace('nav-item_', '');

            // Ctrl/Cmd + Arrow keys for reordering
            if ((e.ctrlKey || e.metaKey) && !e.shiftKey) {
                switch (e.key) {
                    case 'ArrowUp':
                        e.preventDefault();
                        this.moveTabUp(formsetId);
                        break;
                    case 'ArrowDown':
                        e.preventDefault();
                        this.moveTabDown(formsetId);
                        break;
                    case 'Home':
                        e.preventDefault();
                        this.moveTabToBeginning(formsetId);
                        break;
                    case 'End':
                        e.preventDefault();
                        this.moveTabToEnd(formsetId);
                        break;
                }
            }
        });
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
     * Destroy the sortable instance
     */
    destroy() {
        if (this.sortableInstance) {
            this.sortableInstance.destroy();
            this.sortableInstance = null;
        }
    }

    /**
     * Reinitialize sortable (useful after DOM changes)
     */
    reinitialize() {
        this.destroy();
        this.initializeSortable();
    }

    /**
     * Handle window resize events
     */
    handleResize() {
        this.updateConfiguration();
    }
}

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = DragDropManager;
} else if (typeof window !== 'undefined') {
    window.DragDropManager = DragDropManager;
}

} // End of if (typeof DragDropManager === 'undefined')
