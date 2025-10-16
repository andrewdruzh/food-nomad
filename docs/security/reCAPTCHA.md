# 🛡️ Google reCAPTCHA Enterprise Integration

This module integrates [Google reCAPTCHA Enterprise](https://cloud.google.com/recaptcha-enterprise/docs) to assess the risk of frontend actions using secure tokens and risk analysis.

---

## 📦 Components

### `assessment.py`

Handles reCAPTCHA assessment creation and risk evaluation.

```python
from google.cloud import recaptchaenterprise_v1

def create_assessment(project_id, recaptcha_key, token, recaptcha_action):
    # Creates an assessment, verifies the token, checks action, returns risk score.
```

- Logs and prints debug info.
- Verifies that token and action are valid.
- Returns a recaptchaenterprise_v1.Assessment object.
- Logs risk score and reasons.

**Docs:** [Interpret Assessment](https://cloud.google.com/recaptcha-enterprise/docs/interpret-assessment)

### `authenticate.py`

Performs implicit authentication using Application Default Credentials (ADC).

```
from google.cloud import storage

def authenticate_implicit_with_adc(project_id):
    # Lists storage buckets to verify ADC is working.
```

Set up ADC: https://cloud.google.com/docs/authentication/external/set-up-adc

### `service_account_keys.py`

Create and delete service account keys securely.

```
from google.oauth2 import service_account

def create_key(service_account_email):
    # Creates and prints base64-encoded service account key (save it securely).

def delete_key(full_key_name):
    # Deletes a service account key by its full name.
```

🔐 Ensure key security — keys cannot be downloaded again later.
## ✅ Setup Checklist
- Enable reCAPTCHA Enterprise API in your GCP project.
- Register your site and get the reCAPTCHA site key.
- Configure ADC or use service account keys.
- Add scoring logic in your application using the returned score.

## 🔒 Security Notes

- Always check both token_properties.valid and token_properties.action.
- Log risk analysis reasons and score.
- Keep service account keys private and rotate regularly.

# Usage

Add your API credentials and reCAPTCHA keys to environment variables.

### `settings.py`

```
# ReCaptcha settings
DISABLE_RECAPTCHA = False
RECAPTCHA_REQUIRED_SCORE = 0.65  # Minimum score to accept the request
```

### `.env`
```
# Google reCAPTCHA V3 Settings (Test)
RECAPTCHA_PRIVATE_KEY_TEST=recaptcha-private-key
RECAPTCHA_SITE_KEY_TEST=recaptcha-public-key
RECAPTCHA_PROJECT_ID_TEST=google-project-id

# Production
RECAPTCHA_PRIVATE_KEY_PROD=recaptcha-private-key
RECAPTCHA_SITE_KEY_PROD=recaptcha-public-key
RECAPTCHA_PROJECT_ID_PROD=google-project-id

# Google ADC setup (optional)
GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
```

## 🧾 HTML Integration

Pass `recaptcha_site_key` and `recaptcha_action` from your view:

```
context = {
    'recaptcha_site_key': settings.RECAPTCHA_SITE_KEY, 
    'recaptcha_action': 'contact_form'
    }
```

Then, use the g-recaptcha class and required attributes in your template:

```
<button class="g-recaptcha btn btn-primary form-group"
        type="submit"
        data-sitekey="{{ recaptcha_site_key }}"
        data-callback="onSubmit"
        data-action="{{ recaptcha_action }}">
    Send
</button>
```

- class="g-recaptcha": Required by Google's JS API
- data-sitekey: Inject your site key via template
- data-callback: JS function triggered on successful validation
- data-action: Must match the recaptcha_action used in backend assessment

📄 Docs: [reCAPTCHA V3 Instrumentation](https://cloud.google.com/recaptcha/docs/instrument-web-pages?hl=de)
