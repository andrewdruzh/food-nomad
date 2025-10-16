/**
 * MenuWizard Module Index - Loads all modules in correct order
 * 
 * This file ensures all modules are loaded in the correct dependency order:
 * 1. TabManager (base functionality)
 * 2. DragDropManager (depends on TabManager)
 * 3. CropperManager (independent)
 * 4. MenuWizard (main coordinator that uses all modules)
 */

// Load modules in dependency order
// Note: In a real application, you might use a module bundler like Webpack or Rollup
// For now, we assume these are loaded via script tags in the correct order

// The modules should be loaded in this order in the HTML:
// 1. TabManager.js
// 2. DragDropManager.js  
// 3. CropperManager.js
// 4. MenuWizard.js

// Export the main MenuWizard class as the default export
if (typeof window !== 'undefined') {
    // Browser environment - modules are loaded via script tags
    window.MenuWizardModules = {
        TabManager: window.TabManager,
        DragDropManager: window.DragDropManager,
        CropperManager: window.CropperManager,
        MenuWizard: window.MenuWizard
    };
}

// For Node.js/CommonJS environments
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        TabManager: require('./TabManager'),
        DragDropManager: require('./DragDropManager'),
        CropperManager: require('./CropperManager'),
        MenuWizard: require('./MenuWizard')
    };
}
