// Initialize django-formset-js-improved
$(function($) {
    $('#formset').formset({
        'animateForms': true,
        'reorderMode': 'animate'
    });

    // Translates jQuery event to vanilla JS
    $('#formset').on('formAdded', '[data-formset-form]', function(event) {
        let nativeEvent = new CustomEvent('formAddedJS', { bubbles: true });
        event.target.dispatchEvent(nativeEvent);
    });

    $('#formset').on('formDeleted', '[data-formset-form]', function(event) {
        let nativeEvent = new CustomEvent('formDeletedJS', { bubbles: true });
        event.target.dispatchEvent(nativeEvent);
    });

});