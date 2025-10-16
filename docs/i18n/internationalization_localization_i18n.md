# Django Modeltranslation & DeepL Integration Guide

This document explains how to set up `django-modeltranslation` with your `MyApp` model and integrate automatic 
DeepL-powered translations using Django signals.

---

## 1. Installation & Configuration

Install the required package:

```bash
pip install django-modeltranslation
```

Update your settings.py:

```python
    INSTALLED_APPS = [
        ...
        'modeltranslation',
        ...
    ]
    
    LANGUAGES = [
        ('en', 'English'),
        ('de', 'German'),
        ...
    ]
    LANGUAGE_CODE = 'en-uk'  # Default language
    
    MODELTRANSLATION_DEFAULT_LANGUAGE = 'en'
    MODELTRANSLATION_LANGUAGES = ['en', 'de']
```
## 2. Define Translatable Model Fields

Add a list called `__translatable_fields__` to  `MyApp/models.py`. This list is used by: 
- management commands (i.e. migrate_translatable_fields.py) to automatically copy existing content into the translation fields.
- signals to automatically translate content via the function auto_translate_instance().

```python
    from django.db import models
    from django.conf import settings
    
    class MyModel(models.Model):
        author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='blog_posts')
        title = models.CharField(max_length=200, unique=True)
        content = models.TextField(blank=True, null=True)
        # ... your other fields ...
    
        __translatable_fields__ = ['title', 'content'] # <-- define translatable fields here
```

## 3. Register Translation Options

Create `MyApp/translation.py`:

```Python
    from modeltranslation.translator import translator, TranslationOptions
    from .models import MyModel
    
    class MyModelTranslationOptions(TranslationOptions):
        fields = tuple([field for field in MyModel.__translatable_fields__])
    
    translator.register(MyModel, MyModelTranslationOptions)
```

## 4. Migrate Database

Generate and apply migrations:

```python
    python manage.py makemigrations blog
    python manage.py migrate
```

## 5. Register the Model in Admin

In `MyApp/admin.py`:

```python
    from django.contrib import admin
    from .models import MyApp
    from modeltranslation.admin import TranslationAdmin
    
    @admin.register(MyApp)
    class MyAppAdmin(TranslationAdmin):
        pass
```

## 6. Integrate the DeepL Auto-Translation Signal

Place your DeepL auto-translation signal code in main/i18n/signals.py (or another appropriate location).

In `main/apps.py`:

```python
    from django.apps import AppConfig
    
    class MainConfig(AppConfig):
        name = 'main'
    
        def ready(self):
            import main.i18n.signals
```

In `main/__init__.py`:

```python
    default_app_config = 'main.apps.MainConfig'
```

## 7. Templates

Use translated fields in your templates:

```python
    {{ myapp.title }}         {# Current language #}
    {{ myapp.title_de }}      {# Always German #}
```


If you use `{{ blogpost.title }}` and your middleware/view is set up for i18n, the correct translation is selected automatically.

---

## 8. Migrating and Translating Existing Content

When you introduce `django-modeltranslation` to a project with pre-existing data, your original fields (such as `title`, `content`, etc.) will remain filled, but the new translation fields (e.g., `title_en`, `title_de`) will be empty.

### Migration Steps for Existing Data

**1. Migrate Original Content into Default Language Fields**

- After setting up modeltranslation and running your database migrations, you should copy the existing values from your original fields into the corresponding translation fields for your default language (e.g., `title` → `title_en`).
- Use the provided management command (see `main/management/commands/migrate_translatable_fields.py`) to automate this step.
- This command iterates through all models that declare `__translatable_fields__`, and copies the original field value to the default language translation field if it is empty.
- This process ensures that existing content remains accessible under the new translation-aware setup and appears correctly on your site.

**2. Generating Automatic Translations for Other Languages**

- After migrating the default language content, you may want to auto-translate it into your additional languages (e.g., from `title_en` to `title_de`).
- This can be achieved by triggering your DeepL (or other service) auto-translation signal—either by saving each object manually, or by writing and running a dedicated management command that loops over all objects and fills in missing translations.
- Review the translated content for quality, especially if you plan to make it user-facing immediately.

**3. Manual Correction and Review**

- After automatic translation, editors and admins should manually review and, if necessary, correct translations for style, tone, or accuracy.
- This is especially important for public-facing content or branded messaging.

### Best Practices

- Always **back up your database** before running bulk migration or translation scripts.
- Test your migration process on a staging or development environment before applying to production.
- Inform editors about the change in workflow and how to maintain translations going forward.
- Document any custom logic or conventions your project uses (e.g., formality settings for certain languages, fallback behavior, etc.).

---