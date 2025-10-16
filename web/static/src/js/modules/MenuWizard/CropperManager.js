/**
 * CropperManager - Module for managing image cropping functionality
 * 
 * Features:
 * - Cropper.js integration and initialization
 * - Real-time coordinate capture and storage
 * - Multiple field naming pattern support
 * - Modal and inline cropping support
 * - Form integration (simple forms and formsets)
 * - Preview generation and management
 * - Coordinate validation and fallback handling
 */

// Prevent duplicate class declaration
if (typeof CropperManager === 'undefined') {
class CropperManager {
    constructor(options = {}) {
        this.defaultViewMode = options.viewMode || 1;
        this.defaultAspectRatio = options.aspectRatio || 1/1;
        this.defaultMinCropBoxWidth = options.minCropBoxWidth || 200;
        this.defaultMinCropBoxHeight = options.minCropBoxHeight || 200;
        this.defaultPreviewSelector = options.previewSelector || '.js-crop-preview';
        
        this.activeCropper = null;
        this.cropBoxData = null;
        this.canvasData = null;
        this.previewUpdateTimeout = null;
        
        // Store multiple cropper instances by unique ID
        this.croppers = {};
        
        this.init();
    }

    init() {
        this.setupEventListeners();
    }

    /**
     * Setup event listeners for cropper functionality
     */
    setupEventListeners() {
        // File input change events
        $(document).on('change', '.image-input-wrapper input.img-orig', (e) => {
            this.handleImageInputChange(e);
        });

        // Cropper dimension button clicks
        $('.cropper-dimensions').on('click', () => {
            this.handleCropperDimensionsClick();
        });

        // Crop button clicks
        $('.crop-button').on('click', (e) => {
            this.handleCropButtonClick(e);
        });

        // Modal events
        $('#modal-xl').on('shown.bs.modal', () => {
            this.handleModalShown();
        }).on('hidden.bs.modal', () => {
            this.handleModalHidden();
        });

        // Course picture form tab clicks
        $('#coursePictureFormTab').on('click', () => {
            this.handleCoursePictureTabClick();
        });

        // Zoom controls
        $('.js-zoom-in').on('click', () => {
            this.zoomIn();
        });

        $('.js-zoom-out').on('click', () => {
            this.zoomOut();
        });

        // Crop and upload button
        $('.js-crop-and-upload').on('click', () => {
            this.handleCropAndUpload();
        });

        // Reset crop button
        $(document).on('click', '[data-reset-crop]', (e) => {
            this.handleResetCrop(e);
        });

        // Reset crop button (legacy)
        $('.js-reset-crop').on('click', () => {
            this.handleLegacyResetCrop();
        });

        // Copy images to main page
        $('.copy-images-to-main-page').on('click', () => {
            this.handleCopyImagesToMainPage();
        });

        // Form submission handler
        $(document).on('submit', 'form', (e) => {
            this.handleFormSubmit(e);
        });
    }

    /**
     * Extract formset ID from image element ID
     */
    getIdNumber(formsetId) {
        return formsetId.replace('id_', '').split('-').slice(0, -1).join("-");
    }

    /**
     * Initialize Cropper.js instance
     */
    initializeCropper($image, viewMode = null, aspectRatio = null, minCropBoxWidth = null, minCropBoxHeight = null, previewSelector = null, uniqueId = null) {
        // Use defaults if not provided
        viewMode = viewMode || this.defaultViewMode;
        aspectRatio = aspectRatio || this.defaultAspectRatio;
        minCropBoxWidth = minCropBoxWidth || this.defaultMinCropBoxWidth;
        minCropBoxHeight = minCropBoxHeight || this.defaultMinCropBoxHeight;
        previewSelector = previewSelector || this.defaultPreviewSelector;

        // Check if image element exists and is valid
        if (!$image || !$image.length || !$image[0]) {
            console.error("CropperManager: Image element not found or invalid");
            return;
        }
        
        // Get unique ID for this cropper instance
        const cropperId = uniqueId || $image.attr('id') || 'cropper-' + Date.now();

        // Safely destroy existing cropper if it exists
        try {
            $image.cropper('destroy');
        } catch (e) {
            console.log("No existing cropper to destroy for:", cropperId);
        }
        
        // Remove any leftover Cropper.js DOM elements for this specific image
        $image.siblings('.cropper-container').remove();
        
        // Clean up any cropper-related classes and data from the image
        $image.removeClass('cropper-hidden').removeData('cropper');
        $image.removeClass(function(index, className) {
            return (className.match(/(^|\s)cropper-\S+/g) || []).join(' ');
        });
        
        // Get stored crop box and canvas data for this specific cropper
        const storedData = this.croppers[cropperId] || {};

        // Find the correct preview selector - look for preview in the same container as the image
        let actualPreviewSelector = previewSelector;
        if (previewSelector) {
            // Check if the preview element exists
            const $container = $image.closest('.collapse, .row, .container');
            console.log("Looking for preview in container:", $container.attr('id') || 'no-id');
            
            // If previewSelector is already a jQuery object, use it directly
            if (previewSelector.jquery || previewSelector.nodeType) {
                actualPreviewSelector = previewSelector;
                console.log("Preview selector is jQuery object, using directly");
            } else {
                // If it's a string selector, find the element
                const $previewInContainer = $container.find(previewSelector);
                
                if ($previewInContainer.length === 0) {
                    // Fallback: look for any preview in the same container
                    const $fallbackPreview = $container.find('.js-crop-preview');
                    if ($fallbackPreview.length > 0) {
                        actualPreviewSelector = $fallbackPreview;
                        console.log("Using fallback preview selector for:", cropperId, "Found:", $fallbackPreview.length, "elements");
                    } else {
                        console.warn("No preview element found for:", cropperId, "Container:", $container.attr('id'));
                        actualPreviewSelector = null;
                    }
                } else {
                    actualPreviewSelector = $previewInContainer;
                    console.log("Found preview element for:", cropperId, "Count:", $previewInContainer.length);
                }
            }
        }

        // Initialize new cropper
        const cropperOptions = {
            viewMode: viewMode,
            aspectRatio: aspectRatio,
            minCropBoxWidth: minCropBoxWidth,
            minCropBoxHeight: minCropBoxHeight,
            autoCropArea: 0.8,
            background: false,
            guides: true,
            center: true,
            highlight: true,
            cropBoxMovable: true,
            cropBoxResizable: true,
            toggleDragModeOnDblclick: false,
            ready: () => {
                if (storedData.canvasData) {
                    $image.cropper("setCanvasData", storedData.canvasData);
                }
                if (storedData.cropBoxData) {
                    $image.cropper("setCropBoxData", storedData.cropBoxData);
                }
            },
            crop: (event) => {
                this.handleCropEvent($image, event);
                // Auto-save state on every crop change
                this.saveCropperState($image);
                // Update preview manually if needed
                this.updatePreview($image, actualPreviewSelector);
            },
            cropmove: (event) => {
                // Save state during crop movement
                this.saveCropperState($image);
                // Update preview during movement with throttling
                clearTimeout(this.previewUpdateTimeout);
                this.previewUpdateTimeout = setTimeout(() => {
                    this.updatePreview($image, actualPreviewSelector);
                }, 50); // Throttle updates to every 50ms
            }
        };

        // Only add preview if we found a valid preview element
        if (actualPreviewSelector) {
            // Convert jQuery object to DOM element for Cropper.js
            let previewElement;
            if (actualPreviewSelector.jquery) {
                previewElement = actualPreviewSelector[0];
            } else {
                previewElement = actualPreviewSelector;
            }
            
            // Ensure the preview element exists and is visible
            if (previewElement && previewElement.length !== undefined) {
                console.log("Setting preview element for:", cropperId, "Element:", previewElement);
                cropperOptions.preview = previewElement;
            } else {
                console.warn("Preview element is invalid for:", cropperId, "Element:", previewElement);
            }
        } else {
            console.warn("No preview selector found for:", cropperId);
        }

        $image.cropper(cropperOptions);

        // Verify preview is working after initialization
        setTimeout(() => {
            if (actualPreviewSelector && actualPreviewSelector.length > 0) {
                // Ensure preview element has proper styling
                const $preview = $(actualPreviewSelector);
                
                // Remove any img elements from preview - they interfere with background-image
                $preview.find('img').remove();
                
                $preview.css({
                    'overflow': 'hidden',
                    'background-size': 'cover',
                    'background-position': 'center center',
                    'background-repeat': 'no-repeat'
                });
                
                // Hide placeholder when preview is active
                $preview.find('.js-preview-placeholder').hide();
                
                // Check if cropper has set the background image
                const previewStyle = $preview.css('background-image');
                if (previewStyle && previewStyle !== 'none') {
                    console.log("Preview is working for:", cropperId, "Background:", previewStyle.substring(0, 50) + "...");
                } else {
                    console.warn("Preview element found but no background image set for:", cropperId);
                    
                    // Try to manually set preview using cropper's getCroppedCanvas
                    try {
                        const cropperData = $image.cropper('getData');
                        const canvas = $image.cropper('getCroppedCanvas', {
                            width: 240,  // Double resolution for better quality
                            height: 240,
                            minWidth: 240,
                            minHeight: 240,
                            maxWidth: 240,
                            maxHeight: 240,
                            fillColor: '#fff',
                            imageSmoothingEnabled: true,
                            imageSmoothingQuality: 'high'
                        });
                        
                        if (canvas) {
                            const dataURL = canvas.toDataURL('image/png', 0.9); // High quality PNG
                            $preview.css('background-image', `url(${dataURL})`);
                            console.log("Manually set preview background for:", cropperId);
                        }
                    } catch (e) {
                        console.warn("Could not manually set preview:", e);
                        // Show placeholder if no background image
                        $preview.find('.js-preview-placeholder').show();
                    }
                }
                
                // Additional check: try to get cropper data and verify preview
                try {
                    const cropperData = $image.cropper('getData');
                    console.log("Cropper data for preview verification:", cropperData);
                } catch (e) {
                    console.warn("Could not get cropper data for preview verification:", e);
                }
            }
        }, 100);

        // Store the cropper instance
        this.croppers[cropperId] = {
            instance: $image,
            canvasData: storedData.canvasData || null,
            cropBoxData: storedData.cropBoxData || null
        };
        
        this.activeCropper = $image;
        
        console.log("Cropper initialized with ID:", cropperId, "Preview:", actualPreviewSelector ? "found" : "not found");
    }

    /**
     * Update preview manually using cropper's getCroppedCanvas
     */
    updatePreview($image, previewSelector) {
        if (!previewSelector || previewSelector.length === 0) return;
        
        const $preview = $(previewSelector);
        if ($preview.length === 0) return;
        
        try {
            // Create high-resolution canvas for better quality
            const canvas = $image.cropper('getCroppedCanvas', {
                width: 240,  // Double resolution for better quality
                height: 240,
                minWidth: 240,
                minHeight: 240,
                maxWidth: 240,
                maxHeight: 240,
                fillColor: '#fff',
                imageSmoothingEnabled: true,
                imageSmoothingQuality: 'high'
            });
            
            if (canvas) {
                const dataURL = canvas.toDataURL('image/png', 0.9); // High quality PNG
                $preview.css('background-image', `url(${dataURL})`);
                $preview.find('.js-preview-placeholder').hide();
            }
        } catch (e) {
            console.warn("Could not update preview:", e);
        }
    }

    /**
     * Handle crop event - real-time coordinate capture
     */
    handleCropEvent($image, event) {
        const data = $image.cropper('getData');
        const nameAttr = $image.attr('name') || $image.attr('id') || '';
        const prefix = nameAttr !== '' ? nameAttr + '-' : '';
        
        // Ensure we have valid crop data before setting values
        if (data && typeof data.x !== 'undefined' && typeof data.y !== 'undefined' && 
            typeof data.width !== 'undefined' && typeof data.height !== 'undefined') {
            
            this.saveCropCoordinates(data, prefix);
        }
    }

    /**
     * Save crop coordinates to hidden form fields
     */
    saveCropCoordinates(data, prefix = '') {
        // Try multiple field patterns to ensure coordinates are saved
        const coordinateFields = [
            // Pattern 1: Direct fields (no prefix)
            { x: '#id_x', y: '#id_y', width: '#id_width', height: '#id_height' },
            // Pattern 2: With prefix
            { x: '#id_' + prefix + 'x', y: '#id_' + prefix + 'y', width: '#id_' + prefix + 'width', height: '#id_' + prefix + 'height' },
            // Pattern 3: With dash separator
            { x: '#id_' + prefix + 'x', y: '#id_' + prefix + 'y', width: '#id_' + prefix + 'width', height: '#id_' + prefix + 'height' }
        ];
        
        let saved = false;
        for (let i = 0; i < coordinateFields.length; i++) {
            const fields = coordinateFields[i];
            if ($(fields.x).length && $(fields.y).length && $(fields.width).length && $(fields.height).length) {
                $(fields.x).val(Math.round(data["x"]));
                $(fields.y).val(Math.round(data["y"]));
                $(fields.width).val(Math.round(data["width"]));
                $(fields.height).val(Math.round(data["height"]));
                
                console.log("Crop data saved using pattern", i, ":", {
                    x: Math.round(data["x"]),
                    y: Math.round(data["y"]),
                    width: Math.round(data["width"]),
                    height: Math.round(data["height"])
                });
                saved = true;
                break;
            }
        }
        
        if (!saved) {
            console.warn("Could not find coordinate fields to save crop data");
            console.log("Available hidden fields:", $('input[type="hidden"]').map(function() { return $(this).attr('id'); }).get());
        }
    }

    /**
     * Get crop data from active cropper
     */
    getCropData($image, formPrefix = '') {
        // Check if image and cropper exist
        if (!$image || !$image.length || !$image[0]) {
            console.error("CropperManager: Image element not found or invalid");
            return null;
        }

        let cropData;
        try {
            cropData = $image.cropper("getData");
        } catch (e) {
            console.error("CropperManager: Error getting crop data:", e);
            return null;
        }

        // Omit the dash if formPrefix is an empty string
        const prefix = formPrefix !== '' ? formPrefix + '-' : '';

        // Validate and save crop data
        if (cropData && typeof cropData.x !== 'undefined' && typeof cropData.y !== 'undefined' && 
            typeof cropData.width !== 'undefined' && typeof cropData.height !== 'undefined') {
            
            this.saveCropCoordinates(cropData, prefix);
            return cropData;
        } else {
            console.warn("CropperManager: Invalid crop data received:", cropData);
            return null;
        }
    }

    /**
     * Handle image input change events
     */
    handleImageInputChange(e) {
        const $wrapper = $(e.target).closest('.image-input-wrapper');
        const idAttr = e.target.id || '';
        const previewName = idAttr.replace('id_', '').split('-').slice(0, -1).join('-');
        const $container = $wrapper.closest('.collapse');
        const $inlinePreviewHost = $container.find('.js-cropper-preview');
        
        // Find the preview element in the same container
        const $previewElement = $container.find('.js-crop-preview');
        const previewSelector = $previewElement.length > 0 ? $previewElement : null;
        
        // Create unique image ID based on formset prefix
        const uniqueImageId = 'image-' + previewName;

        if (e.target.files && e.target.files[0]) {
            const reader = new FileReader();
            reader.onload = (e) => {
                const html = '<img src="#" class="img-fluid" alt="img" style="max-width:100%; width: 500px; height: auto;" id="' + uniqueImageId + '">';
                
                // Place the large crop image after the file input wrapper
                if (!$container.find('#' + uniqueImageId).length) {
                    $wrapper.after(html);
                } else {
                    $container.find('#' + uniqueImageId).remove();
                    $wrapper.after(html);
                }
                
                const $image = $container.find('#' + uniqueImageId);
                $image.attr('src', e.target.result).attr('name', previewName).attr('data-formset-id', previewName);
                
                // Initialize cropper with unique ID and correct preview selector
                this.initializeCropper($image, this.defaultViewMode, 1/1, this.defaultMinCropBoxWidth, this.defaultMinCropBoxHeight, previewSelector, uniqueImageId);
            };
            reader.readAsDataURL(e.target.files[0]);
        }
    }

    /**
     * Handle cropper dimensions button click
     */
    handleCropperDimensionsClick() {
        // Try to find any active cropper image
        let $image = this.activeCropper;
        
        // Fallback to legacy #image
        if (!$image || !$image.length) {
            $image = $("#image");
        }
        
        // Try to find any image with cropper initialized
        if (!$image || !$image.length) {
            $image = $('img[id^="image-"]').filter(function() {
                return $(this).data('cropper') !== undefined;
            }).first();
        }
        
        if ($image && $image.length) {
            this.getCropData($image, $image.attr('name'));
        }
    }

    /**
     * Handle crop button click
     */
    handleCropButtonClick(e) {
        const idImageToCrop = 'img_' + $(e.target).attr('id').substring(1);
        const imagePath = document.getElementById(idImageToCrop).src;
        const uniqueImageId = 'image-crop-' + Date.now();
        const imageTag = '<img src="#" id="' + uniqueImageId + '" class="img-fluid" alt="img" style="max-width:100%; width: 500px; height: auto;">';

        $("#cropped-preview").html(imageTag);

        // Re-initialize cropper with new image
        const $image = $('#' + uniqueImageId);
        $image.attr('src', imagePath);
        this.initializeCropper($image, this.defaultViewMode, this.defaultAspectRatio, this.defaultMinCropBoxWidth, this.defaultMinCropBoxHeight, null, uniqueImageId);
    }

    /**
     * Handle modal shown event
     */
    handleModalShown() {
        // Try to find the active cropper or any image that needs cropper
        let $image = this.activeCropper;
        
        if (!$image || !$image.length) {
            // Try to find any image with id starting with "image-"
            $image = $('img[id^="image-"]').first();
        }
        
        // Fallback to legacy #image
        if (!$image || !$image.length) {
            $image = $('#image');
        }
        
        if ($image && $image.length) {
            const uniqueId = $image.attr('id');
            this.initializeCropper($image, this.defaultViewMode, this.defaultAspectRatio, this.defaultMinCropBoxWidth, this.defaultMinCropBoxHeight, null, uniqueId);
        }
    }

    /**
     * Handle modal hidden event
     */
    handleModalHidden() {
        // Save data for all active croppers, not just one
        Object.keys(this.croppers).forEach(cropperId => {
            const cropperData = this.croppers[cropperId];
            if (cropperData && cropperData.instance && cropperData.instance.length) {
                try {
                    const $image = cropperData.instance;
                    cropperData.cropBoxData = $image.cropper("getCropBoxData");
                    cropperData.canvasData = $image.cropper("getCanvasData");
                } catch (e) {
                    // Cropper already destroyed or not initialized
                    console.log("Could not save cropper data for:", cropperId);
                }
            }
        });
        
        // Legacy support - also check for #image
        const $legacyImage = $('#image');
        if ($legacyImage.length) {
            try {
                this.cropBoxData = $legacyImage.cropper("getCropBoxData");
                this.canvasData = $legacyImage.cropper("getCanvasData");
                $legacyImage.cropper("destroy");
                $legacyImage.remove();
            } catch (e) {
                // Cropper already destroyed
            }
        }
        
        // Remove orphaned Cropper.js DOM elements
        $('.cropper-container, .cropper-wrap-box, .cropper-canvas, .cropper-drag-box, .cropper-modal, .cropper-view-box, .cropper-face, .cropper-line, .cropper-point').remove();
    }

    /**
     * Handle course picture form tab click
     */
    handleCoursePictureTabClick() {
        // Re-initialize all visible croppers when tab is shown
        Object.keys(this.croppers).forEach(cropperId => {
            const cropperData = this.croppers[cropperId];
            if (cropperData && cropperData.instance && cropperData.instance.length && cropperData.instance.is(':visible')) {
                const $image = cropperData.instance;
                const uniqueId = $image.attr('id');
                this.initializeCropper($image, this.defaultViewMode, this.defaultAspectRatio, this.defaultMinCropBoxWidth, this.defaultMinCropBoxHeight, null, uniqueId);
            }
        });
        
        // Also check for legacy #image
        const $legacyImage = $('#image');
        if ($legacyImage.length && $legacyImage.is(':visible')) {
            this.initializeCropper($legacyImage, this.defaultViewMode, this.defaultAspectRatio, this.defaultMinCropBoxWidth, this.defaultMinCropBoxHeight, null, 'image');
        }
    }

    /**
     * Zoom in
     */
    zoomIn() {
        // Try active cropper first
        let $image = this.activeCropper;
        
        // Fallback to legacy #image
        if (!$image || !$image.length || !$image.data('cropper')) {
            $image = $('#image');
        }
        
        // Try to find any image with cropper initialized
        if (!$image || !$image.length || !$image.data('cropper')) {
            $image = $('img[id^="image-"]').filter(function() {
                return $(this).data('cropper') !== undefined;
            }).first();
        }
        
        if ($image && $image.length && $image.data('cropper')) {
            $image.cropper("zoom", 0.1);
        }
    }

    /**
     * Zoom out
     */
    zoomOut() {
        // Try active cropper first
        let $image = this.activeCropper;
        
        // Fallback to legacy #image
        if (!$image || !$image.length || !$image.data('cropper')) {
            $image = $('#image');
        }
        
        // Try to find any image with cropper initialized
        if (!$image || !$image.length || !$image.data('cropper')) {
            $image = $('img[id^="image-"]').filter(function() {
                return $(this).data('cropper') !== undefined;
            }).first();
        }
        
        if ($image && $image.length && $image.data('cropper')) {
            $image.cropper("zoom", -0.1);
        }
    }

    /**
     * Handle reset crop button click
     */
    handleResetCrop(e) {
        const $button = $(e.target);
        const $wrapper = $button.closest('.image-input-wrapper');
        const $container = $wrapper.closest('.collapse');
        
        // Find the cropper image in this container
        const $image = $container.find('img[id^="image-"]').filter(function() {
            return $(this).data('cropper') !== undefined;
        }).first();
        
        if ($image.length && $image.data('cropper')) {
            try {
                // Reset the cropper to default crop box
                $image.cropper('reset');
                
                // Clear coordinate fields
                const formsetPrefix = this.getFormsetPrefix($wrapper);
                this.clearCoordinateFields($container, formsetPrefix);
                
                // Update preview
                const $preview = $container.find('.js-crop-preview');
                if ($preview.length) {
                    setTimeout(() => {
                        this.updatePreview($image, $preview);
                    }, 100);
                }
                
                console.log("Crop reset for:", $image.attr('id'));
            } catch (error) {
                console.error("Error resetting crop:", error);
            }
        } else {
            console.warn("No active cropper found to reset");
        }
    }

    /**
     * Get formset prefix from wrapper
     */
    getFormsetPrefix($wrapper) {
        const $hiddenIdField = $wrapper.closest('form, [data-formset-form]').find('input[type="hidden"][name$="-id"]');
        if ($hiddenIdField.length) {
            const name = $hiddenIdField.attr('name');
            return name.replace('-id', '');
        }
        return '';
    }

    /**
     * Handle legacy reset crop button click (for image_cropping_form.html)
     */
    handleLegacyResetCrop() {
        // Try to find the active cropper image
        let $image = this.activeCropper;
        
        // Fallback to legacy #image
        if (!$image || !$image.length) {
            $image = $('#image');
        }
        
        // Try to find any image with cropper initialized
        if (!$image || !$image.length) {
            $image = $('img[id^="image-"]').filter(function() {
                return $(this).data('cropper') !== undefined;
            }).first();
        }
        
        if ($image.length && $image.data('cropper')) {
            try {
                // Reset the cropper to default crop box
                $image.cropper('reset');
                
                // Clear coordinate fields
                const fields = ['#id_x', '#id_y', '#id_width', '#id_height'];
                fields.forEach(field => {
                    if ($(field).length) {
                        $(field).val('');
                    }
                });
                
                // Update preview
                const $preview = $('.js-crop-preview');
                if ($preview.length) {
                    setTimeout(() => {
                        this.updatePreview($image, $preview);
                    }, 100);
                }
                
                console.log("Legacy crop reset for:", $image.attr('id'));
            } catch (error) {
                console.error("Error resetting legacy crop:", error);
            }
        } else {
            console.warn("No active cropper found to reset");
        }
    }

    /**
     * Handle crop and upload button click
     */
    handleCropAndUpload() {
        const modalImageField = document.getElementById('id_pic_orig_cropper');
        const mainPageImageField = document.getElementById('id_pic_orig');
        
        // Try to find the active cropper image
        let $image = this.activeCropper;
        
        // Fallback strategies
        if (!$image || !$image.length) {
            $image = $('img[id^="image-"]').filter(function() {
                return $(this).data('cropper') !== undefined;
            }).first();
        }
        
        if (!$image || !$image.length) {
            $image = $("#image");
        }

        // Check if image element exists
        if (!$image || !$image.length || !$image[0]) {
            alert("Image element not found. Please refresh the page and try again.");
            return false;
        }

        // Ensure crop data is captured before proceeding
        const cropData = this.getCropData($image, $image.attr("name") || $image.attr("id"));

        // Validate that crop data exists
        if (!cropData || typeof cropData.x === 'undefined' || typeof cropData.y === 'undefined' || 
            typeof cropData.width === 'undefined' || typeof cropData.height === 'undefined') {
            alert("Please select the area you want to crop by dragging on the image.");
            return false;
        }

        const selectedFile = modalImageField.files[0];
        if (!selectedFile) {
            alert("Please select an image file first.");
            return false;
        }
        
        const fileList = new DataTransfer();
        fileList.items.add(selectedFile);

        // Assign the new FileList to the main page image field
        mainPageImageField.files = fileList.files;
    }

    /**
     * Handle copy images to main page button click
     */
    handleCopyImagesToMainPage() {
        const formMainPagePrefix = $('#modal').data('mainformprefix');
        const formModalPrefix = $('#modal-content-xl').data('formprefix');
        const mainPageImageField = $("#id_" + formMainPagePrefix + "-pic_orig");
        
        // Try to find the active cropper image
        let $image = this.activeCropper;
        
        // Fallback strategies
        if (!$image || !$image.length) {
            $image = $('img[id^="image-"]').filter(function() {
                return $(this).data('cropper') !== undefined;
            }).first();
        }
        
        if (!$image || !$image.length) {
            $image = $("#image");
        }
        
        // Check if image element exists
        if (!$image || !$image.length || !$image[0]) {
            alert("Image element not found. Please refresh the page and try again.");
            return false;
        }

        const cropData = this.getCropData($image, $image.attr("name") || $image.attr("id"));

        // Validate crop data before proceeding
        if (!cropData || typeof cropData.x === 'undefined' || typeof cropData.y === 'undefined' || 
            typeof cropData.width === 'undefined' || typeof cropData.height === 'undefined') {
            alert("Please select the area you want to crop by dragging on the image.");
            return false;
        }

        // Copy coordinates to main page
        this.copyCoordinatesToMainPage(cropData, formMainPagePrefix);

        // Handle thumbnail preview
        this.updateThumbnailPreview($image, formMainPagePrefix);

        // Copy image files
        this.copyImageFiles(formModalPrefix, mainPageImageField);

        // Hide modals
        $('#modal').modal('hide');
        $('#modal-xl').modal('hide');
    }

    /**
     * Copy coordinates to main page fields
     */
    copyCoordinatesToMainPage(cropData, formMainPagePrefix) {
        let coordinateSaved = false;
        
        // Strategy 1: Direct prefix match
        const directFields = {
            x: "#id_" + formMainPagePrefix + "-x",
            y: "#id_" + formMainPagePrefix + "-y", 
            width: "#id_" + formMainPagePrefix + "-width",
            height: "#id_" + formMainPagePrefix + "-height"
        };
        
        if ($(directFields.x).length && $(directFields.y).length && $(directFields.width).length && $(directFields.height).length) {
            $(directFields.x).val(Math.round(cropData["x"]));
            $(directFields.y).val(Math.round(cropData["y"]));
            $(directFields.width).val(Math.round(cropData["width"]));
            $(directFields.height).val(Math.round(cropData["height"]));
            coordinateSaved = true;
        }
        
        // Strategy 2: Find all coordinate fields and copy to matching ones
        if (!coordinateSaved) {
            $('input[id$="-x"], input[id$="_x"]').each(function() {
                const $xField = $(this);
                const fieldId = $xField.attr('id');
                const prefix = fieldId.replace(/[-_]x$/, '').replace(/^id_/, '');
                
                const patterns = [
                    { x: '#id_' + prefix + '-x', y: '#id_' + prefix + '-y', w: '#id_' + prefix + '-width', h: '#id_' + prefix + '-height' },
                    { x: '#id_' + prefix + '_x', y: '#id_' + prefix + '_y', w: '#id_' + prefix + '_width', h: '#id_' + prefix + '_height' }
                ];
                
                for (let p = 0; p < patterns.length; p++) {
                    const pattern = patterns[p];
                    if ($(pattern.x).length && $(pattern.y).length && $(pattern.w).length && $(pattern.h).length) {
                        $(pattern.x).val(Math.round(cropData["x"]));
                        $(pattern.y).val(Math.round(cropData["y"]));
                        $(pattern.w).val(Math.round(cropData["width"]));
                        $(pattern.h).val(Math.round(cropData["height"]));
                        
                        coordinateSaved = true;
                        return false; // break out of each loop
                    }
                }
            });
        }
    }

    /**
     * Update thumbnail preview
     */
    updateThumbnailPreview($image, formMainPagePrefix) {
        const thumbnailId = "image-placeholder";
        let $imagePlaceholder = $('#' + thumbnailId);
        
        if (!$imagePlaceholder.length) {
            $imagePlaceholder = $('#' + thumbnailId + "_" + formMainPagePrefix);
        }

        const hxGet = $imagePlaceholder.attr("hx-get");

        $imagePlaceholder.replaceWith('<img alt="img" id="image-placeholder" width="200px" style="max-width:100%;cursor: pointer;">');
        $('#image-placeholder').attr({
            "id": thumbnailId,
            "src": $image.attr('src'),
            "class": "img-fluid rounded shadow-sm",
            "hx-get": hxGet,
            "hx-trigger": "click",
            "hx-target": "#modal-placeholder-xl",
        });
        
        // Show preview container when image is processed
        $('.js-preview-container').show();

        htmx.process($('#' + thumbnailId)[0]);
    }

    /**
     * Copy image files from modal to main page
     */
    copyImageFiles(formModalPrefix, mainPageImageField) {
        const fileList = new DataTransfer();
        let idx = 0;
        const formsetElements = [];

        // Collect all formset elements
        while (true) {
            const modalImageField = $("#id_" + formModalPrefix + "-" + idx + "-pic_orig");

            if (!modalImageField.length) {
                break;
            } else if (idx > 20) {
                console.log("Possible problem occurred.");
                break;
            }
            
            formsetElements.push(modalImageField);
            idx++;
        }

        // Copy files
        formsetElements.forEach(modalImageField => {
            const selectedFile = modalImageField.prop('files')[0];
            if (selectedFile) {
                fileList.items.add(selectedFile);
            }
        });

        // Assign the new FileList to the main page image field
        mainPageImageField.files = fileList.files;
    }

    /**
     * Handle form submission - ensure coordinates are captured
     */
    handleFormSubmit(e) {
        // Save crop data from all active croppers before form submission
        Object.keys(this.croppers).forEach(cropperId => {
            const cropperData = this.croppers[cropperId];
            if (cropperData && cropperData.instance && cropperData.instance.length) {
                try {
                    const $image = cropperData.instance;
                    if ($image.data('cropper')) {
                        const cropData = $image.cropper('getData');
                        const formsetId = $image.attr('data-formset-id') || $image.attr('name') || '';
                        if (cropData && typeof cropData.x !== 'undefined') {
                            this.saveCropCoordinates(cropData, formsetId);
                        }
                    }
                } catch (err) {
                    console.error('CropperManager: Error saving cropper data for:', cropperId, err);
                }
            }
        });
        
        // Check if there are any coordinate fields that need values
        const $coordinateFields = $('input[id$="-x"], input[id$="_x"]');
        if ($coordinateFields.length > 0) {
            
            // Check if any coordinate fields are empty
            const emptyCoordinates = [];
            $coordinateFields.each(function() {
                const $field = $(this);
                const value = $field.val();
                
                if (!value || value === '' || value === '0') {
                    emptyCoordinates.push($field.attr('id'));
                }
            });
            
            if (emptyCoordinates.length > 0) {
                // Try to get coordinates from any active cropper
                const $activeImage = this.activeCropper || $('#image');
                if ($activeImage && $activeImage.length && $activeImage.data('cropper')) {
                    try {
                        const cropData = $activeImage.cropper('getData');
                        if (cropData && typeof cropData.x !== 'undefined') {
                            this.fillEmptyCoordinates(cropData);
                        }
                    } catch (err) {
                        console.error('CropperManager: Error getting cropper data on form submit:', err);
                    }
                }
            }
        }
    }

    /**
     * Fill empty coordinate fields with crop data
     */
    fillEmptyCoordinates(cropData) {
        $('input[id$="-x"], input[id$="_x"]').each(function() {
            const $xField = $(this);
            const fieldId = $xField.attr('id');
            const prefix = fieldId.replace(/[-_]x$/, '').replace(/^id_/, '');
            
            if (!$xField.val() || $xField.val() === '' || $xField.val() === '0') {
                const patterns = [
                    { x: '#id_' + prefix + '-x', y: '#id_' + prefix + '-y', w: '#id_' + prefix + '-width', h: '#id_' + prefix + '-height' },
                    { x: '#id_' + prefix + '_x', y: '#id_' + prefix + '_y', w: '#id_' + prefix + '_width', h: '#id_' + prefix + '_height' }
                ];
                
                for (let p = 0; p < patterns.length; p++) {
                    const pattern = patterns[p];
                    if ($(pattern.y).length && $(pattern.w).length && $(pattern.h).length) {
                        $(pattern.x).val(Math.round(cropData["x"]));
                        $(pattern.y).val(Math.round(cropData["y"]));
                        $(pattern.w).val(Math.round(cropData["width"]));
                        $(pattern.h).val(Math.round(cropData["height"]));
                        
                        break;
                    }
                }
            }
        });
    }

    /**
     * Save cropper state for a specific image
     */
    saveCropperState($image) {
        if (!$image || !$image.length || !$image.data('cropper')) {
            return;
        }
        
        const cropperId = $image.attr('id');
        if (!cropperId) return;
        
        try {
            const cropBoxData = $image.cropper("getCropBoxData");
            const canvasData = $image.cropper("getCanvasData");
            
            if (this.croppers[cropperId]) {
                this.croppers[cropperId].cropBoxData = cropBoxData;
                this.croppers[cropperId].canvasData = canvasData;
                console.log("Cropper state saved for:", cropperId);
            }
        } catch (e) {
            console.warn("Could not save cropper state for:", cropperId, e);
        }
    }

    /**
     * Save all active cropper states
     */
    saveAllCropperStates() {
        Object.keys(this.croppers).forEach(cropperId => {
            const cropperData = this.croppers[cropperId];
            if (cropperData && cropperData.instance && cropperData.instance.length) {
                this.saveCropperState(cropperData.instance);
            }
        });
    }

    /**
     * Save cropper states for all images in a specific form/container
     */
    saveCroppersInContainer(container) {
        const $container = $(container);
        const $images = $container.find('img[id^="image-"]').filter(function() {
            return $(this).data('cropper') !== undefined;
        });
        
        $images.each((index, img) => {
            this.saveCropperState($(img));
        });
        
        console.log(`Saved ${$images.length} cropper(s) in container`);
    }

    /**
     * Clear cropper instance and reset image area
     */
    clearCropperAndImage(context) {
        // Determine scope for clearing operations
        const $scope = context ? $(context) : $('body');
        
        // Find all images with croppers in the scope
        let $images = $scope.find('img[id^="image-"]').filter(function() {
            return $(this).data('cropper') !== undefined;
        });
        
        // Also include legacy #image
        const $legacyImage = $scope.find('#image');
        if ($legacyImage.length) {
            $images = $images.add($legacyImage);
        }
        
        // Destroy each cropper instance
        $images.each((index, img) => {
            const $image = $(img);
            const imageId = $image.attr('id');
            
            if ($image.data('cropper')) {
                try {
                    $image.cropper('destroy');
                    $image.removeData('cropper');
                    
                    // Remove from croppers storage
                    if (imageId && this.croppers[imageId]) {
                        delete this.croppers[imageId];
                    }
                } catch (e) {
                    console.log("Error destroying cropper for:", imageId);
                }
            }
            
            // Clean up image element
            $image.removeClass('cropper-hidden').removeAttr('style');
            $image.removeClass(function(index, className) {
                return (className.match(/(^|\s)cropper-\S+/g) || []).join(' ');
            });
            
            // Remove the image element
            $image.remove();
        });
        
        // Clear preview areas within scope
        $scope.find('.js-crop-preview').css('background-image', 'none');
        
        // Show preview containers and placeholders within scope
        $scope.find('.js-preview-container').show();
        $scope.find('.js-preview-placeholder').show();
        
        // Clear coordinate fields within scope
        this.clearCoordinateFields($scope, context);
        
        // Remove orphaned Cropper.js DOM elements
        $scope.find('.cropper-container, .cropper-wrap-box, .cropper-canvas, .cropper-drag-box, .cropper-modal, .cropper-view-box, .cropper-face, .cropper-line, .cropper-point').remove();
        
        // Hide modal if open
        $('#imageCropModal').modal('hide');
    }

    /**
     * Clear coordinate fields within scope
     */
    clearCoordinateFields($scope, context) {
        if (context) {
            // Find the form or formset container
            const $formContainer = $(context).closest('form, [data-formset-form], .image-input-wrapper');
            
            // Extract formset prefix from the context
            let formsetPrefix = '';
            const $hiddenIdField = $formContainer.find('input[type="hidden"][name$="-id"]');
            if ($hiddenIdField.length) {
                const name = $hiddenIdField.attr('name');
                formsetPrefix = name.replace('-id', '');
            } else {
                // Fallback: try to extract from input names in the container
                const $firstInput = $formContainer.find('input[type="file"], input[type="text"], input[type="hidden"]').first();
                if ($firstInput.length) {
                    const inputName = $firstInput.attr('name');
                    if (inputName) {
                        const parts = inputName.split('-');
                        if (parts.length >= 2) {
                            formsetPrefix = parts.slice(0, -1).join('-');
                        }
                    }
                }
            }
            
            // Clear only coordinates that match the formset prefix
            if (formsetPrefix) {
                $scope.find('input[id*="' + formsetPrefix + '"][id$="-x"], input[id*="' + formsetPrefix + '"][id$="_x"], input[id*="' + formsetPrefix + '"][id$="-y"], input[id*="' + formsetPrefix + '"][id$="_y"], input[id*="' + formsetPrefix + '"][id$="-width"], input[id*="' + formsetPrefix + '"][id$="_width"], input[id*="' + formsetPrefix + '"][id$="-height"], input[id*="' + formsetPrefix + '"][id$="_height"]').val('');
            } else {
                // Fallback: clear all coordinate fields within the scope
                $scope.find('input[id$="-x"], input[id$="_x"], input[id$="-y"], input[id$="_y"], input[id$="-width"], input[id$="_width"], input[id$="-height"], input[id$="_height"]').val('');
            }
        } else {
            // No context provided, clear all coordinate fields
            $scope.find('input[id$="-x"], input[id$="_x"], input[id$="-y"], input[id$="_y"], input[id$="-width"], input[id$="_width"], input[id$="-height"], input[id$="_height"]').val('');
        }
    }

    /**
     * Update cropper configuration
     */
    updateConfiguration(options) {
        if (options.viewMode !== undefined) this.defaultViewMode = options.viewMode;
        if (options.aspectRatio !== undefined) this.defaultAspectRatio = options.aspectRatio;
        if (options.minCropBoxWidth !== undefined) this.defaultMinCropBoxWidth = options.minCropBoxWidth;
        if (options.minCropBoxHeight !== undefined) this.defaultMinCropBoxHeight = options.minCropBoxHeight;
        if (options.previewSelector !== undefined) this.defaultPreviewSelector = options.previewSelector;
    }

    /**
     * Get current active cropper instance
     */
    getActiveCropper() {
        return this.activeCropper;
    }

    /**
     * Destroy all cropper instances
     */
    destroy() {
        // Destroy all stored cropper instances
        Object.keys(this.croppers).forEach(cropperId => {
            const cropperData = this.croppers[cropperId];
            if (cropperData && cropperData.instance && cropperData.instance.length) {
                try {
                    cropperData.instance.cropper('destroy');
                } catch (e) {
                    console.log("Error destroying cropper:", cropperId);
                }
            }
        });
        
        // Clear the croppers storage
        this.croppers = {};
        
        // Destroy active cropper if it exists
        if (this.activeCropper) {
            try {
                this.activeCropper.cropper('destroy');
            } catch (e) {
                // Already destroyed
            }
            this.activeCropper = null;
        }
        
        // Remove all Cropper.js DOM elements
        $('.cropper-container, .cropper-wrap-box, .cropper-canvas, .cropper-drag-box, .cropper-modal, .cropper-view-box, .cropper-face, .cropper-line, .cropper-point').remove();
    }
}

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = CropperManager;
} else if (typeof window !== 'undefined') {
    window.CropperManager = CropperManager;
}

} // End of if (typeof CropperManager === 'undefined')
