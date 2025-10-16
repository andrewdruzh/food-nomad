$(function() {
    // toggle if checkbox is selected or not. currently used for dinner_schedule
    $('.toggle_active').on('click', function() {
        var chkbox_id = $(this).attr('id');

        if ($("#" + chkbox_id).is(':checked')) {
            $("[for=" + chkbox_id + "]").prop('disabled', false);
            }
        else {
            $("[for=" + chkbox_id + "]").prop('disabled', true);
            $("[for=" + chkbox_id + "]").val("");
            }
    });
});