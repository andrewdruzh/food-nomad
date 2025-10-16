import os
from django.conf import settings


def debug(request):
    """
    returns the 'DEBUG' variable from settings.py

    context processor, which is used in template tags. With it, you can call {{ DEBUG }} to get the variable
    """

    return {'DEBUG': settings.DEBUG}

def admin_url(request):
    """
    Args:
        request:

    Returns: URL for the admin page, definded in .env or environment variables
    """
    return {'ADMIN_URL': settings.ADMIN_URL}

def recaptcha_setting(request):
    return {
        'DISABLE_RECAPTCHA': getattr(settings, 'DISABLE_RECAPTCHA', False)
    }

def ui_mode(request):
    """
    toggles between guest/host navbar/sidebar
    """
    mode = request.session.get("ui_mode", "guest")
    if mode == "host":
        current_user = request.user
        if not (current_user.is_authenticated and any([current_user.is_admin, current_user.is_superuser, current_user.is_staff, current_user.has_perm("main.host")])):
            mode = "guest"
            request.session["ui_mode"] = "guest"
    return {"UI_MODE": mode}
