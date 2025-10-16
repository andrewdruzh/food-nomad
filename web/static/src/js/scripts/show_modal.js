;(function(){
    const modal = new bootstrap.Modal(document.getElementById('modal'))
    const modalXL = new bootstrap.Modal(document.getElementById('modal-xl'))

    let shouldCloseModal = true; // Variable to track whether the modal should be closed

    htmx.on('htmx:afterSwap', (e) => {
        if ( document.getElementById('modal-content') ) {
            if ( e.detail.target.id === 'modal-placeholder' ) {
                modal.show()
            }
        } else if ( document.getElementById('modal-content-xl') ) {
             if ( e.detail.target.id === 'modal-placeholder-xl' ) {
                modalXL.show()
                }
            }
    })

    htmx.on('htmx:beforeSwap', (e) => {

        if ( shouldCloseModal ) {
            if ( document.getElementById('modal-content') || document.getElementById('modal-content-xl') ) {
                if ( e.detail.target.id === 'modal-placeholder' && !e.detail.xhr.response ) {
                    modal.hide()
                } else if ( e.detail.target.id === 'modal-placeholder-xl' && !e.detail.xhr.response ) {
                    modalXL.hide()
                }
            }
        }
    })

    htmx.on('htmx:beforeRequest', (e) => {
        // this code is used with event listener on $(".copy-images-to-main-page") in "cropper_script.js"
        var dataFormPrefix = e.target.getAttribute("data-mainformprefix")

        $("#modal").attr('data-mainformprefix', dataFormPrefix)
        $("#modal-xl").attr('data-mainformprefix', dataFormPrefix)

        if ( e.detail.target.id === 'modal-placeholder' || e.detail.target.id === 'modal-placeholder-xl' ) {
            shouldCloseModal = true; // Reset the flag before each request
        }
    })

    htmx.on('htmx:afterRequest', (e) => {
        if ( (e.detail.target.id === 'modal-placeholder' || e.detail.target.id === 'modal-placeholder-xl' ) && typeof e.detail.xhr.getResponseHeader('closeModal') === 'boolean' ) {
            shouldCloseModal = e.detail.xhr.getResponseHeader('closeModal');
            }
    })

    htmx.on('hidden.bs.modal', (e) => {
        if (document.getElementById('modal-content-xl')) {
            document.getElementById('modal-placeholder-xl').innerHTML = ''
        } else if (document.getElementById('modal-content')) {
            document.getElementById('modal-placeholder').innerHTML = ''
        }

    })

    $(document).on('closeModal', function () {
        modalXL.hide()
    });
})()