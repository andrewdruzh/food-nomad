# 🛡️ CSPMiddleware

This middleware dynamically generates a **Content Security Policy (CSP)** header using a securely generated nonce for inline scripts. It's useful for improving frontend security while allowing controlled use of inline `<script>` tags.

---

## 🔧 How It Works

- A secure **nonce** is generated for each request using `secrets.token_urlsafe(16)`.
- The nonce is stored in `request.csp_nonce` so it can be accessed in templates using `{{ request.csp_nonce }}`.
- CSP directives are pulled from Django `settings.py` and rendered dynamically, including the `nonce` for `script-src`.
- A final CSP string is assembled and set as the `Content-Security-Policy` header in the response.

---

## 📄 Example Django Settings

In your `settings.py`, define:

```python
CSP_DEFAULT_SRC = ["'self'"]
CSP_SCRIPT_SRC = ["'self'", "'nonce-{nonce}'"]
CSP_STYLE_SRC = ["'self'", "'unsafe-inline'"]
CSP_IMG_SRC = ["'self'", "data:"]
CSP_FONT_SRC = ["'self'"]
CSP_OBJECT_SRC = ["'none'"]
CSP_FRAME_SRC = []
CSP_CONNECT_SRC = []
CSP_FRAME_ANCESTORS = ["'none'"]
CSP_UPGRADE_INSECURE_REQUESTS = True
```

## 🧪 Template Usage

You can use the generated nonce in your templates to allow specific inline scripts:

```
    <script nonce="{{ request.csp_nonce }}">
        // Your inline JS here
    </script>
```

## Installation

Add the middleware in your settings.py:

```
    MIDDLEWARE = [
        ...
        'main.middleware.CSPMiddleware.CSPMiddleware',
        ...
    ]
```

## 🔐 Notes

- Ensures inline scripts are secure via a random per-request nonce.
- The script-src directive must include 'nonce-{nonce}' to allow dynamic replacement.
- Make sure to only include trusted domains or data URIs in settings.

---
**Author:** Adrian Nagy