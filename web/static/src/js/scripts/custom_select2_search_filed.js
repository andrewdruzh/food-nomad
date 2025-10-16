$(function() {
    // Store original values of course fields for change tracking
    var originalCourseValues = {};

    // Function to store original course values after selecting an existing course
    function storeOriginalCourseValues(prefix, idx, courseId) {
        var key = prefix + '-' + idx;
        
        // Use a small delay to ensure AJAX-loaded data is populated
        setTimeout(function() {
            originalCourseValues[key] = {
                courseId: courseId,
                description: $('#id_' + prefix + '-' + idx + '-description').val() || '',
                price: $('#id_' + prefix + '-' + idx + '-price').val() || '',
                tags: $('#id_' + prefix + '-' + idx + '-tags').val() || '',
                course_type: $('#id_' + prefix + '-' + idx + '-course_type').val() || '',
            };
            console.log('Stored original values for', key, ':', originalCourseValues[key]);
        }, 500); // Wait 500ms for AJAX to complete
    }

    // Function to check if any course field has changed
    function hasCoursFieldsChanged(prefix, idx) {
        var key = prefix + '-' + idx;
        var original = originalCourseValues[key];
        
        if (!original) {
            return false; // No original values stored (new course, not existing)
        }

        var currentDescription = $('#id_' + prefix + '-' + idx + '-description').val() || '';
        var currentPrice = $('#id_' + prefix + '-' + idx + '-price').val() || '';
        var currentTags = $('#id_' + prefix + '-' + idx + '-tags').val() || '';
        var currentCourseType = $('#id_' + prefix + '-' + idx + '-course_type').val() || '';

        var changed = (
            currentDescription !== original.description ||
            currentPrice !== original.price ||
            currentTags !== original.tags ||
            currentCourseType !== original.course_type
        );

        if (changed) {
            console.log('Course fields changed for', key);
            console.log('Original:', original);
            console.log('Current:', {
                description: currentDescription,
                price: currentPrice,
                tags: currentTags,
                course_type: currentCourseType
            });
        }

        return changed;
    }

    // Function to auto-check update_course checkbox when fields change
    function autoCheckUpdateCourse(prefix, idx) {
        if (hasCoursFieldsChanged(prefix, idx)) {
            var updateCourseCheckbox = $('#id_' + prefix + '-' + idx + '-update_course');
            if (!updateCourseCheckbox.prop('checked')) {
                updateCourseCheckbox.prop('checked', true);
                
                // Add visual feedback
                updateCourseCheckbox.closest('.form-check').addClass('border border-warning rounded p-2');
                
                console.log('[AUTO-CHECK] update_course checkbox - course will be updated in database');
                console.log('[INFO] If you upload new pictures, old pictures will be DELETED and replaced');
                
                // Show tooltip or notification
                var label = updateCourseCheckbox.closest('.form-check').find('label');
                label.addClass('text-warning fw-bold');
                
                setTimeout(function() {
                    updateCourseCheckbox.closest('.form-check').removeClass('border border-warning rounded p-2');
                    label.removeClass('text-warning fw-bold');
                }, 3000);
            }
        }
    }

    // when using this script, url variables for the ajax request need to be declared within a script tag.
    // create dropdown from database options
    // prefill form fields with existing data
    function prefillDataForSelection($this) {
        // Use event delegation to handle change events for all elements with the attribute 'data-formset-form'
        var selectedCourseId = $this.data('course-id'); // Get the course ID
        var inputSearchField = $this.data("input-field-id") // Get the ID of the search field
        var selectedCourseName = $this.text(); // Get the display name of the selected course

        $.ajax({
          url: menuItemSelectedUrl, // declare this variable outside this file within a script tag. i.e. "const menuItemSelectedUrl = "{% url 'menuitem-selected' %}";"
          method: "GET",
          data: {
            field_id: inputSearchField,
            selected_course: selectedCourseId,
          },
          success: function(response, textStatus, xhr) {
            // Parse the JSON data in the form-variables from the header
            var formVariables = xhr.getResponseHeader('form-variables');
            var FormUpdateData = JSON.parse(formVariables);

            // Access the values and form from the parsed JSON data
            var descriptionId = FormUpdateData.description_id; // String; description field ID
            var tagsId = FormUpdateData.tags_id; // String; tags field ID
            var priceId = FormUpdateData.price_id; // String; price field ID
            var pictures = FormUpdateData.pictures || []; // Array of picture objects
            var menuItemForm = $(response); // the form object

            // Select the form fields from the AJAX response
            var descriptionText = menuItemForm.filter('#' + descriptionId)[0]
            var tagsText = menuItemForm.filter('#' + tagsId)[0]
            var priceText = menuItemForm.filter('#' + priceId)[0]

            // Replace & update the form fields in the DOM with the elements from the AJAX request
            $("#" + descriptionId).html(descriptionText.innerHTML);
            $("#" + priceId).val(priceText.value);
            $("#" + tagsId).val(tagsText.value);

            // Load course pictures if available
            if (pictures && pictures.length > 0) {
                loadCoursePictures(inputSearchField, pictures);
            }
          },
          error: function(xhr, status, error) {
            // Handle any errors that occur during the AJAX request
            console.error(error);
          }
        });
    };

    // Function to load course pictures into the image formset
    // NOTE: This function is for VISUAL PREVIEW ONLY when selecting existing courses
    // The pictures are NOT duplicated - they remain linked to the Course, not MenuItem
    // When saving, the backend will skip creating new CoursePicture objects for existing courses
    function loadCoursePictures(fieldId, pictures) {
        // Extract the menu item index from field_id (e.g., "id_menu_items-0-course_name" -> "0")
        var fieldIdParts = fieldId.split('-');
        var menuItemIndex = fieldIdParts[1]; // Get the index (e.g., "0")
        
        // Find the menu item form container
        var menuItemFormContainer = $('[data-formset-form]').eq(menuItemIndex);
        if (menuItemFormContainer.length === 0) {
            console.warn('Menu item form container not found for index:', menuItemIndex);
            return;
        }
        
        // Find all image preview containers within this menu item
        var previewContainers = menuItemFormContainer.find('.js-crop-preview');
        
        if (previewContainers.length === 0) {
            console.warn('No image preview containers found in menu item', menuItemIndex);
            return;
        }

        console.log('Found', previewContainers.length, 'preview containers, loading', pictures.length, 'pictures (VISUAL PREVIEW ONLY)');

        // Load pictures into existing preview containers
        pictures.forEach(function(picture, index) {
            if (index < previewContainers.length && picture.pic_1x1_url) {
                var previewContainer = $(previewContainers[index]);
                
                // Set the preview image as background
                previewContainer.css({
                    'background-image': 'url(' + picture.pic_1x1_url + ')',
                    'background-size': 'cover',
                    'background-position': 'center',
                    'background-repeat': 'no-repeat'
                });
                
                // Hide the placeholder text
                previewContainer.find('.js-preview-placeholder').hide();
                
                // Store the picture data for later use
                previewContainer.data('course-picture', picture);
                
                console.log('Loaded picture', index + 1, 'of', pictures.length, ':', picture.pic_1x1_url);
            }
        });

        // If there are more pictures than preview containers, log a warning
        if (pictures.length > previewContainers.length) {
            console.warn('More pictures (' + pictures.length + ') than preview containers (' + previewContainers.length + ')');
            console.warn('Consider adding more image forms to display all pictures');
        }

        console.log('Successfully loaded', Math.min(pictures.length, previewContainers.length), 'course pictures');
    }

    $(document.body).on('click', function(event) {
        // Check if the click target is not within the dropdown or the input field
        if (!$(event.target).closest('.dropdown-menu').length &&
            !$(event.target).hasClass('form-control.search-input')) {
            // Clicked outside the dropdown, so reset it
            $('.course-suggestions').html("");
        }
    });

    $('[data-formset-body]').on('click', '.dropdown-item', function() {
        event.preventDefault(); // Prevent immediate handling
        var $this = $(this);

        // Copy value of selected item to search field
        var selectedCourseId = $(this).data('course-id'); // Get the course ID
        var hiddenInputFieldId = $(this).data('hidden-field-id'); // Get the ID of the hidden inputfield
        var inputSearchField = $(this).data("input-field-id") // Get the ID of the search field
        var selectedCourseName = $(this).text(); // Get the display name of the selected course

        // Extract prefix and index from the field ID (e.g., "id_menu_items-0-course_name")
        var fieldIdParts = inputSearchField.split('-');
        var prefix = fieldIdParts[0]; // "id_menu_items"
        var idx = fieldIdParts[1]; // "0"
        
        // Build field IDs correctly
        var descriptionFieldId = prefix + "-" + idx + "-description";
        var tagsFieldId = prefix + "-" + idx + "-tags";
        var priceFieldId = prefix + "-" + idx + "-price";

        // Only show Swal if any field has data
        function safeTrimVal(id) {
            var el = $("#" + id);
            if (!el || el.length === 0) {
                return null;
            }
            var val = el.val();
            return val ? val.trim() : "";
        }

        var hasValue = false;

        ["description", "tags", "price"].forEach(function(field) {
            var id = prefix + "-" + idx + "-" + field;
            var value = safeTrimVal(id);
            if (value !== null && value !== "") {
                hasValue = true;
            }
        });


        var proceed = function() {
            // IMPORTANT: Set the course ID in the hidden field FIRST
            // This ensures the form knows we're using an existing course, not creating a new one
            $('#' + hiddenInputFieldId).val(selectedCourseId);
            
            // Then set the course name in the visible field
            var courseNameField = $("#" + inputSearchField);
            courseNameField.val(selectedCourseName);
            
            // Add visual indicator that this is an existing course
            courseNameField.addClass('border-success');
            setTimeout(function() {
                courseNameField.removeClass('border-success');
            }, 2000); // Remove the green border after 2 seconds
            
            // Clear the search results dropdown
            $("#" + inputSearchField + "-search-results").html("");
            
            // Load course data (description, price, tags, pictures)
            prefillDataForSelection($this);
            
            // Store original values for change tracking
            storeOriginalCourseValues(prefix, idx, selectedCourseId);
            
            // Uncheck update_course checkbox initially (will be auto-checked if user makes changes)
            var updateCourseCheckbox = $('#id_' + prefix + '-' + idx + '-update_course');
            updateCourseCheckbox.prop('checked', false);
            
            console.log('[SELECTED] Existing course:', selectedCourseName, 'ID:', selectedCourseId);
            console.log('[FIELD SET] Hidden field', hiddenInputFieldId, 'set to:', selectedCourseId);
            console.log('[CREATE] Form will create MenuItem with existing course, NOT create new course');
            console.log('[REUSE] Course pictures are REUSED from existing course (no duplication)');
            console.log('[TRACKING] Change tracking enabled - update_course will auto-check on modifications');
        };

        if ( hasValue ) {
            Swal.fire({
                title: "Replace current data?",
                html: "Selecting a course will <strong>override any unsaved changes</strong> in this form.<br> Do you want to proceed?",
                icon: "warning",
                animation: true,
                showCancelButton: true,
                confirmButtonText: "Confirm",
                cancelButtonText: "Cancel",
                customClass: {
                    popup: 'card',
                    confirmButton: 'btn btn-primary text-third',
                    cancelButton: 'btn btn-outline-secondary',
                    htmlContainer: 'mb-2'
                },
            }).then((result) => {
                if (result.isConfirmed) {
                    proceed();
                }
            });
        } else {
            proceed();
        }
    });

    $('[data-formset-body]').on('keyup', '.form-control.search-input', function(event) {
        // Make AJAX request based on the user input on the form field .form-control.search-input. The string
        // triggers a query on the backend which returns the available options in a dropdown.

        if (event.key === 'Escape') {
            // Clear the course suggestions
            $('.course-suggestions').html("");
            return;
        }

        var delay = 350; // Delay in milliseconds // Set the delay in milliseconds (0.x seconds) before making the ajax request
        var $this = $(this); // Capture $(this) in a variable

        var fieldIdParts = $this.attr("id").split('-');
        var hiddenInputFieldId = $('#' + fieldIdParts[0] + "-" + fieldIdParts[1] + "-" + "course");

        // IMPORTANT: Clear the hidden course ID field when user starts typing
        // This ensures we don't accidentally use an old course ID
        var previousValue = hiddenInputFieldId.val();
        hiddenInputFieldId.val("");
        
        if (previousValue) {
            console.log('[CLEAR] Hidden course field cleared (was:', previousValue, ')');
            console.log('[INPUT] User is now typing a NEW course name or searching for another course');
            
            // Remove success border if it exists
            $this.removeClass('border-success');
        }

        // Also clear stored original values so we don't treat this as an existing course anymore
        try {
            var idx = fieldIdParts[1];
            var key1 = (fieldIdParts[0].startsWith('id_') ? fieldIdParts[0].substring(3) : fieldIdParts[0]) + '-' + idx; // e.g., menu_items-0
            var key2 = fieldIdParts[0] + '-' + idx; // e.g., id_menu_items-0
            if (originalCourseValues[key1]) {
                delete originalCourseValues[key1];
            }
            if (originalCourseValues[key2]) {
                delete originalCourseValues[key2];
            }
        } catch (e) {}

        clearTimeout($this.data('timer'));
        var timer = setTimeout(function() {
            var searchText = $this.val(); // Use the captured variable here
            var fieldId = $this.attr('id'); // Field ID of the select field

            // Validate that the search text contains only alphanumeric characters
            if (!/^[a-zA-Z0-9*\s]+$/.test(searchText)) {
                // Display an error message specific to the formset or field
                $this.addClass('is-invalid').next('.invalid-feedback').text('Invalid input. Only alphanumeric characters and * are allowed.'); // Add an error message
                return;
            } else {
                $this.removeClass('is-invalid').next('.invalid-feedback').text(''); // Clear error message
            }

            $.ajax({
              url: queryCoursesUrl, // declare this variable outside this file within a script tag. i.e. "const queryCoursesUrl = "{% url 'menuitem-selected' %}";"
              method: "GET",
              data: {
                field_id: fieldId,
                search_text: searchText
                },
              success: function(response, textStatus, xhr) {
                // Parse the JSON data in the form-variables from the header
                var formVariables = xhr.getResponseHeader('form-variables');
                var FormUpdateData = JSON.parse(formVariables);

                // Access the values and form from the parsed JSON data
                var descriptionId = FormUpdateData.description_id; // String; description field ID
                var courseName = FormUpdateData.course_name; // String; course name field ID
                var courseId = FormUpdateData.course; // String; course id field ID
                var courseOptions = $(response);

                // Replace & update the DOM with the elements from the AJAX request
                $("#" + fieldId + "-search-results").html(courseOptions);
                },
              error: function(xhr, status, error) {
                // Handle any errors that occur during the AJAX request
                console.error(error);
              }
            });
        }, delay);
        // Store the timer ID for later use
        $this.data('timer', timer);
    });

    // Monitor changes to course fields and auto-check update_course checkbox
    $('[data-formset-body]').on('input change', 'textarea[name$="-description"], input[name$="-price"], input[name$="-tags"], select[name$="-course_type"]', function() {
        var $field = $(this);
        var fieldName = $field.attr('name');
        
        if (!fieldName) return;
        
        // Extract prefix and index from field name (e.g., "id_menu_items-0-description" or "menu_items-0-description")
        var parts = fieldName.split('-');
        var idx = parts[parts.length - 2]; // Get the index
        var prefix = parts.slice(0, parts.length - 2).join('-'); // Get the prefix
        
        // For id-prefixed fields, remove the 'id_' prefix for consistency
        if (prefix.startsWith('id_')) {
            prefix = prefix.substring(3);
        }
        
        console.log('Field changed:', fieldName, '| prefix:', prefix, '| idx:', idx);
        
        // Check if fields have changed and auto-check update_course if needed
        autoCheckUpdateCourse(prefix, idx);
    });

    // Also monitor image changes in the nested formset
    $('[data-formset-body]').on('change', 'input[type="file"][name*="course_pictures"]', function() {
        var $field = $(this);
        var fieldName = $field.attr('name');
        
        if (!fieldName) return;
        
        // Extract menu item index from nested formset field name
        // e.g., "menu_items-0-course_pictures-0-pic_orig" -> get the "0" (menu item index)
        var match = fieldName.match(/menu_items-(\d+)-course_pictures/);
        if (match) {
            var idx = match[1];
            var prefix = 'menu_items';

            // Only auto-check update_course if an existing course is selected for this form
            // i.e., hidden course field has a value OR original values were stored after selection
            var hasExistingCourse = $('#id_' + prefix + '-' + idx + '-course').val() || originalCourseValues[prefix + '-' + idx];
            if (!hasExistingCourse) {
                // Creating a new course with an image should NOT auto-check update_course
                return;
            }
            
            console.log('Course picture file selected - auto-checking update_course for menu item', idx);
            
            // Auto-check update_course because user wants to update the course's pictures
            var updateCourseCheckbox = $('#id_' + prefix + '-' + idx + '-update_course');
            if (!updateCourseCheckbox.prop('checked')) {
                updateCourseCheckbox.prop('checked', true);
                
                // Add visual feedback
                updateCourseCheckbox.closest('.form-check').addClass('border border-warning rounded p-2');
                var label = updateCourseCheckbox.closest('.form-check').find('label');
                label.addClass('text-warning fw-bold');
                
                console.log('[AUTO-CHECK] update_course - new image will update course in database');
                console.log('[WARNING] Old course pictures will be DELETED and replaced with new ones');
                
                setTimeout(function() {
                    updateCourseCheckbox.closest('.form-check').removeClass('border border-warning rounded p-2');
                    label.removeClass('text-warning fw-bold');
                }, 3000);
            } else {
                console.log('[INFO] update_course already checked - old pictures will be replaced');
            }
        }
    });
});
