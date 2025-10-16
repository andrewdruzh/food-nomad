/**
 * IMAGE CROPPING WORKFLOW:
 * 1. User uploads image → modal opens → cropper initializes
 * 2. User drags to select crop area → coordinates captured in real-time
 * 3. User clicks "Crop and Upload" → coordinates saved to hidden fields
 * 4. Form submits with crop coordinates → Django processes image
 * 
 * COORDINATE CAPTURE:
 * - Real-time capture during user interaction (crop event)
 * - Button click capture (copy-images-to-main-page)
 * - Fallback capture (global form submit handler)
 * 
 * FIELD NAMING PATTERNS:
 * - Simple forms: #id_x, #id_y, #id_width, #id_height
 * - Formsets: #id_prefix-x, #id_prefix-y, #id_prefix-width, #id_prefix-height
 */

viewMode = 1
aspectRatio = 1/1
minCropBoxHeight = 200
minCropBoxWidth = 200

function getIdNumber(formsetId) {
        // Extract formset ID from image element ID for coordinate field naming
        // Converts 'id_menu_pictures-0-pic_orig' → 'menu_pictures-0'
        var idNumber = formsetId.replace('id_', '').split('-').slice(0, -1).join("-");

        return idNumber;
    }

function initializeCropper($image, viewMode = 1, aspectRatio = 1/1, minCropBoxWidth = 200, minCropBoxHeight = 200, previewSelector = '.js-crop-preview') {
    /**
     * Initialize Cropper.js instance for image cropping.
     * 
     * SETUP:
     * - Creates cropper instance with specified options
     * - Sets up real-time coordinate capture via 'crop' event
     * - Configures preview canvas for visual feedback
     * 
     * COORDINATE CAPTURE:
     * - Captures crop coordinates (x, y, width, height) on every crop change
     * - Automatically saves coordinates to hidden form fields
     * - Handles both simple forms and complex formsets
     */
    // initialize the Cropper preview canvas
    var cropBoxData;
    var canvasData;

    // Check if image element exists and is valid
    if (!$image || !$image.length || !$image[0]) {
        console.error("initializeCropper: Image element not found or invalid");
        return;
    }

    // Safely destroy existing cropper if it exists
    try {
        $image.cropper('destroy');
    } catch (e) {
        console.log("No existing cropper to destroy");
    }
    
    // Remove any leftover Cropper.js DOM elements
    $('.cropper-container, .cropper-wrap-box, .cropper-canvas, .cropper-drag-box, .cropper-modal, .cropper-view-box, .cropper-face, .cropper-line, .cropper-point').remove();
    
    // Clean up any cropper-related classes and data from the image
    $image.removeClass('cropper-hidden').removeData('cropper');
    $image.removeClass(function(index, className) {
        return (className.match(/(^|\s)cropper-\S+/g) || []).join(' ');
    });

    $image.cropper({
        viewMode: viewMode,
        aspectRatio: aspectRatio,
        minCropBoxWidth: minCropBoxWidth,
        minCropBoxHeight: minCropBoxHeight,
        preview: previewSelector,
        ready: function () {
            $image.cropper("setCanvasData", canvasData);
            $image.cropper("setCropBoxData", cropBoxData);
          },
        crop: function(event) {
            // keep hidden fields in sync on every crop
            var data = $image.cropper('getData');
            var nameAttr = $image.attr('name') || $image.attr('id') || '';
            var prefix = nameAttr !== '' ? nameAttr + '-' : '';
            
            // Ensure we have valid crop data before setting values
            if (data && typeof data.x !== 'undefined' && typeof data.y !== 'undefined' && 
                typeof data.width !== 'undefined' && typeof data.height !== 'undefined') {
                
                // Try multiple field patterns to ensure coordinates are saved
                var coordinateFields = [
                    // Pattern 1: Direct fields (no prefix)
                    { x: '#id_x', y: '#id_y', width: '#id_width', height: '#id_height' },
                    // Pattern 2: With prefix
                    { x: '#id_' + prefix + 'x', y: '#id_' + prefix + 'y', width: '#id_' + prefix + 'width', height: '#id_' + prefix + 'height' },
                    // Pattern 3: With dash separator
                    { x: '#id_' + prefix + 'x', y: '#id_' + prefix + 'y', width: '#id_' + prefix + 'width', height: '#id_' + prefix + 'height' }
                ];
                
                var saved = false;
                for (var i = 0; i < coordinateFields.length; i++) {
                    var fields = coordinateFields[i];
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
        }
    });
}

function getCropData($image, formPrefix) {
        /**
         * Extract crop coordinates and save to hidden form fields.
         * 
         * COORDINATE EXTRACTION:
         * - Gets crop data from Cropper.js instance
         * - Extracts x, y, width, height values
         * - Saves to hidden input fields for form submission
         * 
         * FIELD NAMING:
         * - Simple forms: #id_x, #id_y, #id_width, #id_height
         * - Formsets: #id_prefix-x, #id_prefix-y, #id_prefix-width, #id_prefix-height
         * 
         * Args:
         *   $image: jQuery image element with cropper instance
         *   formPrefix: Form prefix including formset index (if applicable)
         */
        // Check if image and cropper exist
        if (!$image || !$image.length || !$image[0]) {
            console.error("getCropData: Image element not found or invalid");
            return;
        }

        var cropData;
        try {
            cropData = $image.cropper("getData");
        } catch (e) {
            console.error("getCropData: Error getting crop data:", e);
            return;
        }

        // Omit the dash if formPrefix is an empty string
        var prefix = formPrefix !== '' ? formPrefix + '-' : '';

        // Validate and assign cropData values to hidden input fields
        if (cropData && typeof cropData.x !== 'undefined' && typeof cropData.y !== 'undefined' && 
            typeof cropData.width !== 'undefined' && typeof cropData.height !== 'undefined') {
            
            // Try multiple field patterns to ensure coordinates are saved
            var coordinateFields = [
                // Pattern 1: Direct fields (no prefix)
                { x: '#id_x', y: '#id_y', width: '#id_width', height: '#id_height' },
                // Pattern 2: With prefix
                { x: '#id_' + prefix + 'x', y: '#id_' + prefix + 'y', width: '#id_' + prefix + 'width', height: '#id_' + prefix + 'height' },
                // Pattern 3: With dash separator
                { x: '#id_' + prefix + 'x', y: '#id_' + prefix + 'y', width: '#id_' + prefix + 'width', height: '#id_' + prefix + 'height' }
            ];
            
            var saved = false;
            for (var i = 0; i < coordinateFields.length; i++) {
                var fields = coordinateFields[i];
                if ($(fields.x).length && $(fields.y).length && $(fields.width).length && $(fields.height).length) {
                    $(fields.x).val(Math.round(cropData["x"]));
                    $(fields.y).val(Math.round(cropData["y"]));
                    $(fields.width).val(Math.round(cropData["width"]));
                    $(fields.height).val(Math.round(cropData["height"]));
                    
                    console.log("getCropData - Crop coordinates saved using pattern", i, ":", {
                        x: Math.round(cropData["x"]),
                        y: Math.round(cropData["y"]),
                        width: Math.round(cropData["width"]),
                        height: Math.round(cropData["height"])
                    });
                    saved = true;
                    break;
                }
            }
            
            if (!saved) {
                console.warn("getCropData - Could not find coordinate fields to save crop data");
                console.log("Available hidden fields:", $('input[type="hidden"]').map(function() { return $(this).attr('id'); }).get());
            }
        } else {
            console.warn("getCropData - Invalid crop data received:", cropData);
        }
    };

$(function () {
    $(document).on('change', '.image-input-wrapper input.img-orig', function(){
        var $wrapper = $(this).closest('.image-input-wrapper');
        var idAttr = this.id || '';
        var previewName = idAttr.replace('id_', '').split('-').slice(0, -1).join('-');
        var $container = $wrapper.closest('.collapse');
        var $inlinePreviewHost = $container.find('.js-cropper-preview');
        var previewSelector = '#' + $container.attr('id') + ' .js-crop-preview';

        if (this.files && this.files[0]){
            var reader = new FileReader();
            reader.onload = function(e){
                var html = '<img src="#" class="img-fluid" alt="img" style="max-width:100%; width: 500px; height: auto;" id="image">';
                // Place the large crop image after the file input wrapper (outside the small preview box)
                if (!$container.find('#image').length){
                    $wrapper.after(html);
                } else {
                    $container.find('#image').remove();
                    $wrapper.after(html);
                }
                var $image = $container.find('#image');
                $image.attr('src', e.target.result).attr('name', previewName);
                // init cropper with preview targeting sibling .img-preview elements
                initializeCropper($image, viewMode, 1/1, minCropBoxWidth, minCropBoxHeight, previewSelector);
            };
            reader.readAsDataURL(this.files[0]);
        }
    });

    $('.cropper-dimensions').on('click', function() {
        /*
        Find initialized cropper image field (#image)
        extract cropping data and assign to hidden input fields
        */
        var $image = $("#image");

        getCropData($image, $image.attr('name'));
    });

    $('.crop-button').click( function() {
        /*
        Select existing image in list for preview and cropping.

        FIND ID OF PICTURE TO CROP
        */

        var idImageToCrop = 'img_' + $(this).attr('id').substring(1);
        var imagePath = document.getElementById(idImageToCrop).src;
        var imageTag = '<img src="#" id="image" class="img-fluid" alt="img" style="max-width:100%; width: 500px; height: auto;">'

        $("#cropped-preview").html(imageTag);

        // Re-initialize cropper with new image
        var $image = $('#image');
        $image.attr('src', imagePath)
        initializeCropper($image, viewMode, aspectRatio, minCropBoxWidth, minCropBoxHeight);
    });

    /*
    SCRIPTS TO HANDLE THE CROPPER BOX
    */

    $("#modal-xl").on("shown.bs.modal", function () {
        /*
            initialize Cropper, when Modal is shown
        */
        var $image = $('#image');

        initializeCropper($image=$image, viewMode, aspectRatio, minCropBoxWidth, minCropBoxHeight);

    }).on("hidden.bs.modal", function () {
        var $image = $('#image');
        var cropBoxData;
        var canvasData;

        try {
            cropBoxData = $image.cropper("getCropBoxData");
            canvasData = $image.cropper("getCanvasData");
            $image.cropper("destroy");
        } catch (e) {
            // Cropper already destroyed or not initialized
        }
        
        // Remove all Cropper.js DOM elements that might be left behind
        $('.cropper-container, .cropper-wrap-box, .cropper-canvas, .cropper-drag-box, .cropper-modal, .cropper-view-box, .cropper-face, .cropper-line, .cropper-point').remove();
        
        // Remove the image element completely
        $image.remove();
    });

    $("#coursePictureFormTab").on("click", function () {
        var $image = $('#image');
        initializeCropper($image, viewMode, aspectRatio, minCropBoxWidth, minCropBoxHeight);
    })

    $(".js-zoom-in").on('click', function () {
        // Enable zoom in button
        var $image = $('#image');
        $image.cropper("zoom", 0.1);
    });

    $(".js-zoom-out").on('click', function () {
        // Enable zoom out button
        var $image = $('#image');
        $image.cropper("zoom", -0.1);
    });

    $(".js-crop-and-upload").on('click', function () {
        /*
        SCRIPT TO COLLECT THE DATA AND POST TO THE SERVER
        formset: no
        with modal: yes
        form submission: main page (outside modal)
        */
        const modalImageField = document.getElementById('id_pic_orig_cropper');
        const mainPageImageField = document.getElementById('id_pic_orig');
        var $image = $("#image");

        // Check if image element exists
        if (!$image || !$image.length || !$image[0]) {
            alert("Image element not found. Please refresh the page and try again.");
            return false;
        }

        // Ensure crop data is captured before proceeding
        getCropData($image, $image.attr("id"));

        // Validate that crop data exists
        var cropData;
        try {
            cropData = $image.cropper("getData");
        } catch (e) {
            console.error("Error getting crop data:", e);
            alert("Error accessing crop data. Please refresh the page and try again.");
            return false;
        }

        if (!cropData || typeof cropData.x === 'undefined' || typeof cropData.y === 'undefined' || 
            typeof cropData.width === 'undefined' || typeof cropData.height === 'undefined') {
            alert("Please select the area you want to crop by dragging on the image.");
            return false;
        }

        const selectedFile = modalImageField.files[0]; // Retrieve the selected file
        if (!selectedFile) {
            alert("Please select an image file first.");
            return false;
        }
        
        const fileList = new DataTransfer(); // Create a new FileList object and add the selected file to it
        fileList.items.add(selectedFile);

        // Assign the new FileList to the main page image field
        mainPageImageField.files = fileList.files;
    });

    // Event listener for the button click
    $(".copy-images-to-main-page").on("click", function () {
        /*
        works
        debug correct crop data
        formset: yes
        with modal: yes
        form submission: main page (outside modal)
        */

        // Extract input field name dynamically.
        // todo: this works statically and only finds the first element
        // todo: make it get the relevent item
        const formMainPagePrefix = $('#modal').data('mainformprefix');
        const formModalPrefix = $('#modal-content-xl').data('formprefix'); // todo: not ideal solution -> it could be modal-content or modal-content-xl
        // Get the values of the fields in the modal
        const mainPageImageField = $("#id_" + formMainPagePrefix + "-pic_orig");

        var $image = $("#image");
        
        // Check if image element exists
        if (!$image || !$image.length || !$image[0]) {
            alert("Image element not found. Please refresh the page and try again.");
            return false;
        }

        var cropData;
        try {
            cropData = $image.cropper("getData");
        } catch (e) {
            console.error("Error getting crop data:", e);
            alert("Error accessing crop data. Please refresh the page and try again.");
            return false;
        }

        // Validate crop data before proceeding
        if (!cropData || typeof cropData.x === 'undefined' || typeof cropData.y === 'undefined' || 
            typeof cropData.width === 'undefined' || typeof cropData.height === 'undefined') {
            alert("Please select the area you want to crop by dragging on the image.");
            return false;
        }

        // Place a thumbnail picture on the main page
        const thumbnailId = "image-placeholder";

        if ( $('#'+ thumbnailId).length ) {
            var $imagePlaceholder = $('#'+ thumbnailId);
        } else {
            var $imagePlaceholder = $('#'+ thumbnailId + "_" + formMainPagePrefix);
        }

        var hxGet = $imagePlaceholder.attr("hx-get");
        var idx = 0;
        var formsetElements = [];

        while ( true ) {
            let modalImageField = $("#id_" + formModalPrefix + "-" + idx + "-pic_orig");

            // Check if the element exists
            if ( !modalImageField.length ) {
                break;  // Exit the loop if the element doesn't exist
            } else if ( idx > 20 ) {
                console.log("Possible problem occured.")
                break;
            }
            // Add the current element to the array
            formsetElements.push(modalImageField);
            // Increment the index for the next iteration
            idx++;
        }

        console.log("formset elements: " + formsetElements)

        // Copy the values to the corresponding fields on the main page
        
        // Try multiple strategies to copy coordinates to main page
        var coordinateSaved = false;
        
        // Strategy 1: Direct prefix match
        var directFields = {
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
                var $xField = $(this);
                var fieldId = $xField.attr('id');
                var prefix = fieldId.replace(/[-_]x$/, '').replace(/^id_/, '');
                
                
                // Try to find matching y, width, height fields
                var patterns = [
                    { x: '#id_' + prefix + '-x', y: '#id_' + prefix + '-y', w: '#id_' + prefix + '-width', h: '#id_' + prefix + '-height' },
                    { x: '#id_' + prefix + '_x', y: '#id_' + prefix + '_y', w: '#id_' + prefix + '_width', h: '#id_' + prefix + '_height' }
                ];
                
                for (var p = 0; p < patterns.length; p++) {
                    var pattern = patterns[p];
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
        
        // Strategy 3: Copy to ALL coordinate fields found (fallback)
        if (!coordinateSaved) {
            $('input[id$="-x"], input[id$="_x"]').each(function() {
                var $xField = $(this);
                var fieldId = $xField.attr('id');
                var prefix = fieldId.replace(/[-_]x$/, '').replace(/^id_/, '');
                
                // Try both patterns
                var patterns = [
                    { x: '#id_' + prefix + '-x', y: '#id_' + prefix + '-y', w: '#id_' + prefix + '-width', h: '#id_' + prefix + '-height' },
                    { x: '#id_' + prefix + '_x', y: '#id_' + prefix + '_y', w: '#id_' + prefix + '_width', h: '#id_' + prefix + '_height' }
                ];
                
                for (var p = 0; p < patterns.length; p++) {
                    var pattern = patterns[p];
                    if ($(pattern.y).length && $(pattern.w).length && $(pattern.h).length) {
                        $(pattern.x).val(Math.round(cropData["x"]));
                        $(pattern.y).val(Math.round(cropData["y"]));
                        $(pattern.w).val(Math.round(cropData["width"]));
                        $(pattern.h).val(Math.round(cropData["height"]));
                        
                        coordinateSaved = true;
                        break;
                    }
                }
            });
        }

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

        // Copy image to main page image field
        var fileList = new DataTransfer(); // Create a new FileList object and add the selected file to it

        for ( let modalImageField of formsetElements ) {
            let selectedFile = modalImageField.prop('files')[0]; // Retrieve the selected file from the formset element

            console.log("selected file " + selectedFile);

            // Check if a file is selected
            if (selectedFile) {
                fileList.items.add(selectedFile);
            }
        }

        // Assign the new FileList to the main page image field
        mainPageImageField.files = fileList.files;

        // Assign the new FileList to the main page image field
        $('#modal').modal('hide')
        $('#modal-xl').modal('hide')
    });

    // Additional handler to ensure coordinates are captured before main form submission
    $(document).on('submit', 'form', function(e) {
        
        // Check if there are any coordinate fields that need values
        var $coordinateFields = $('input[id$="-x"], input[id$="_x"]');
        if ($coordinateFields.length > 0) {
            
            // Check if any coordinate fields are empty
            var emptyCoordinates = [];
            $coordinateFields.each(function() {
                var $field = $(this);
                var fieldId = $field.attr('id');
                var value = $field.val();
                
                if (!value || value === '' || value === '0') {
                    emptyCoordinates.push(fieldId);
                }
            });
            
            if (emptyCoordinates.length > 0) {
                
                // Try to get coordinates from any active cropper
                var $activeImage = $('#image');
                if ($activeImage.length && $activeImage.hasClass('cropper-hidden') === false) {
                    try {
                        var cropData = $activeImage.cropper('getData');
                        if (cropData && typeof cropData.x !== 'undefined') {
                            
                            // Copy to all empty coordinate fields
                            $('input[id$="-x"], input[id$="_x"]').each(function() {
                                var $xField = $(this);
                                var fieldId = $xField.attr('id');
                                var prefix = fieldId.replace(/[-_]x$/, '').replace(/^id_/, '');
                                
                                if (!$xField.val() || $xField.val() === '' || $xField.val() === '0') {
                                    var patterns = [
                                        { x: '#id_' + prefix + '-x', y: '#id_' + prefix + '-y', w: '#id_' + prefix + '-width', h: '#id_' + prefix + '-height' },
                                        { x: '#id_' + prefix + '_x', y: '#id_' + prefix + '_y', w: '#id_' + prefix + '_width', h: '#id_' + prefix + '_height' }
                                    ];
                                    
                                    for (var p = 0; p < patterns.length; p++) {
                                        var pattern = patterns[p];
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
                    } catch (err) {
                        console.error('DEBUG: Error getting cropper data on form submit:', err);
                    }
                }
            }
        }
    });
});

/**
 * Clear cropper instance and reset image area.
 * Used when removing/clearing image files.
 */
function clearCropperAndImage(context) {
    /**
     * Clear cropper instance and reset image area.
     * Used when removing/clearing image files.
     * 
     * Args:
     *   context: Optional jQuery context element to limit scope of clearing.
     *            If not provided, clears all elements on page.
     */
    var $image = $('#image');
    
    // Destroy cropper instance
    if ($image.length && $image.data('cropper')) {
        try {
            $image.cropper('destroy');
            $image.removeData('cropper');
        } catch (e) {
            // Cropper already destroyed or not initialized
        }
    }
    
    // Remove the image element completely
    $image.remove();
    
    // Determine scope for clearing operations
    var $scope = context ? $(context) : $('body');
    
    // Clear preview areas within scope
    $scope.find('.js-crop-preview').css('background-image', 'none');
    
    // Hide preview containers within scope
    $scope.find('.js-preview-container').hide();
    
    // Clear coordinate fields within scope
    // Only clear coordinates that belong to the same formset/form as the context
    if (context) {
        // Find the form or formset container
        var $formContainer = $(context).closest('form, [data-formset-form], .image-input-wrapper');
        
        // Extract formset prefix from the context (e.g., "menu_pictures-0" or "course_pictures-1")
        var formsetPrefix = '';
        var $hiddenIdField = $formContainer.find('input[type="hidden"][name$="-id"]');
        if ($hiddenIdField.length) {
            var name = $hiddenIdField.attr('name');
            formsetPrefix = name.replace('-id', '');
        } else {
            // Fallback: try to extract from input names in the container
            var $firstInput = $formContainer.find('input[type="file"], input[type="text"], input[type="hidden"]').first();
            if ($firstInput.length) {
                var inputName = $firstInput.attr('name');
                if (inputName) {
                    // Extract prefix (e.g., "menu_pictures-0-pic_orig" -> "menu_pictures-0")
                    var parts = inputName.split('-');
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
        // No context provided, clear all coordinate fields (legacy behavior)
        $scope.find('input[id$="-x"], input[id$="_x"], input[id$="-y"], input[id$="_y"], input[id$="-width"], input[id$="_width"], input[id$="-height"], input[id$="_height"]').val('');
    }
    
    // Remove all Cropper.js DOM elements that might be left behind
    $('.cropper-container, .cropper-wrap-box, .cropper-canvas, .cropper-drag-box, .cropper-modal, .cropper-view-box, .cropper-face, .cropper-line, .cropper-point').remove();
    
    // Also remove any cropper-related elements that might be attached to the image
    if ($image.length) {
        $image.removeClass('cropper-hidden').removeAttr('style');
        // Remove any cropper-related data attributes
        $image.removeData('cropper');
        // Clear any cropper-related CSS classes
        $image.removeClass(function(index, className) {
            return (className.match(/(^|\s)cropper-\S+/g) || []).join(' ');
        });
    }
    
    // Hide modal if open
    $('#imageCropModal').modal('hide');
}