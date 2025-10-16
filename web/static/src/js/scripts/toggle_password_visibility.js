$(".togglePasswordButton").on("click", function () {
    var passwordField = $(this).prev().find(".passwordField");

    if ( passwordField.attr('type') === "password" ) {
      passwordField.attr("type", "text")
      $(this).html('<i class="bi bi-eye-slash"></i>'); // Show eye-slash icon
    } else {
      passwordField.attr('type', "password");
      $(this).html('<i class="bi bi-eye"></i>'); // Show eye icon
    }
});