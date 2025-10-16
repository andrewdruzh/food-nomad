;(function(){
    const toastEl = document.getElementById('toast')
    const toastBody = document.getElementById('toast-body')
    const toast = new bootstrap.Toast(toastEl, { delay: 3000 })

    htmx.on('showMessage', (e) => {
        toastBody.innerText = e.detail.value
        toast.show()
    })
})()