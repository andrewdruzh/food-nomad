# utils/decorators.py
from functools import wraps
from urllib.parse import quote
from django.contrib.auth.decorators import login_required as django_login_required
from django.shortcuts import render, resolve_url
from django.http import HttpResponse
from django.conf import settings
from django.utils.translation import gettext as _
import json

def htmx_aware_login_required(view_func=None, *, mode="redirect", toast_message=_("Please log in to continue.")):
    """
    todo: quick fix decorator. modal "redirect" still not implemented --> see commented out code
    A login_required that adds HTMX support.

    - For non-HTMX: behaves exactly like django.contrib.auth.decorators.login_required
    - For HTMX:
        mode="redirect" -> sends HX-Redirect header for full-page login redirect
        mode="modal"    -> renders login form modal (safe fragment only!)
    """
    def decorator(func):
        @wraps(func)
        def _wrapped_view(request, *args, **kwargs):
            # If authenticated, just run the view
            if request.user.is_authenticated:
                return func(request, *args, **kwargs)

            is_htmx = request.headers.get("HX-Request")
            if is_htmx:


                return HttpResponse(
                    status=204,
                    headers={
                        'closeModal': 'false',
                        'hx-trigger': json.dumps({
                            "loginRequired": None,
                            "showMessage": f"{toast_message}"
                        })
                    })

                """
                todo: redirect / modal logic, to implement later
                login_url = resolve_url(settings.LOGIN_URL)
                next_url = quote(request.get_full_path())

                if mode == "redirect":
                    return HttpResponse(
                        status=401,
                        headers={"HX-Redirect": f"{login_url}?next={next_url}"}
                    )

                elif mode == "modal":
                    context = {
                        "modal_title": _("Sign in to continue"),
                        "modal_form_url": "user/partials/_login.html",
                        "modal_size": "modal-content",
                        "modal_form_id": "modal-login-form",
                        "modal_footer_button_close": True,
                        "modal_footer_button_edit": False,
                        "modal_footer_save_button_submit": True,
                        "target_edit": "",
                        "login_action": f"{login_url}?next={next_url}",
                    }
                    return render(request, "main/components/modal.html", context, status=200)
                """
            # Not HTMX → fall back to standard login_required behavior
            return django_login_required(func)(request, *args, **kwargs)

        return _wrapped_view

    if view_func:
        return decorator(view_func)
    return decorator
