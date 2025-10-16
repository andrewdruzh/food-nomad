$(document).ready(function() {
    function initializeTooltips(context) {
        // context: document or a DOM node (defaults to document)
        context = context || document;
        // Use Bootstrap 5 selector!
        $(context).find('[data-bs-toggle="tooltip"]').tooltip({
            html: true,
            placement: 'top'
        });
    }

    // Initial tooltips
    initializeTooltips();

    // On formset add (jQuery style)
    $('[data-formset-add]').on('click', function() {
        // ...add form logic...
        // For demo, just re-initialize all tooltips (safe in Bootstrap 5)
        initializeTooltips();
    });

    // On custom JS event
    document.getElementById('formset').addEventListener('formAddedJS', function(event) {
        // If your event passes the new node:
        if (event.detail && event.detail.newFormElem) {
            initializeTooltips(event.detail.newFormElem);
        } else {
            initializeTooltips();
        }
    });

    // For HTMX: after swapping content, re-init tooltips
    document.body.addEventListener('htmx:afterSwap', function(evt) {
        // Reinitialize tooltips for dynamically added content
        initializeTooltips();
    });
});

// (OPTIONAL) Remove this vanilla Bootstrap snippet if using jQuery version above:
const tooltipTriggerList = document.querySelectorAll('[data-bs-toggle="tooltip"]')
const tooltipList = [...tooltipTriggerList].map(tooltipTriggerEl => new bootstrap.Tooltip(tooltipTriggerEl))
