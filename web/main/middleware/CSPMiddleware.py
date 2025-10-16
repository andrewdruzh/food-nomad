import secrets
from django.conf import settings
from django.urls import resolve

class CSPMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        nonce = secrets.token_urlsafe(16)  # Generate a secure nonce
        request.csp_nonce = nonce  # Store nonce in request for templates

        # Per-path CSP logic
        CSP_WHITELISTING = getattr(settings, "CSP_WHITELISTING", [])
        path = request.path
        is_relaxed = any(path.startswith(url_prefix) for url_prefix in CSP_WHITELISTING)

        # Allow for route-based customization
        script_src_attr = getattr(settings, "CSP_SCRIPT_SRC_ATTR", ["'self'"])
        if is_relaxed:
            # Relax inline event handler restrictions
            script_src_attr = ["'self'", "'unsafe-inline'"]

        # Prepare policy, using defaults if not set
        csp_policy = {
            "default-src": getattr(settings, "CSP_DEFAULT_SRC", ["'self'"]),
            "script-src": [src.format(nonce=nonce) for src in getattr(settings, "CSP_SCRIPT_SRC", ["'self'"])],
            "script-src-elem": [src.format(nonce=nonce) for src in getattr(settings, "CSP_SCRIPT_SRC_ELEM", [])],
            "script-src-attr": script_src_attr,
            "style-src": getattr(settings, "CSP_STYLE_SRC", []),
            "img-src": getattr(settings, "CSP_IMG_SRC", []),
            "font-src": getattr(settings, "CSP_FONT_SRC", []),
            "object-src": getattr(settings, "CSP_OBJECT_SRC", []),
            "frame-src": getattr(settings, "CSP_FRAME_SRC", []),
            "connect-src": getattr(settings, "CSP_CONNECT_SRC", []),
            "frame-ancestors": getattr(settings, "CSP_FRAME_ANCESTORS", []),
        }
        if getattr(settings, "CSP_UPGRADE_INSECURE_REQUESTS", False):
            csp_policy["upgrade-insecure-requests"] = []

        # Optional: Support for CSP violation reporting
        report_uri = getattr(settings, "CSP_REPORT_URI", None)
        if report_uri:
            csp_policy["report-uri"] = [report_uri]

        # Convert policy to CSP string
        def join_values(key, value):
            if key == "upgrade-insecure-requests":
                return key  # directive with no value
            return f"{key} {' '.join(value)}"

        csp_header = "; ".join(join_values(k, v) for k, v in csp_policy.items() if v)

        response = self.get_response(request)
        response["Content-Security-Policy"] = csp_header
        return response
