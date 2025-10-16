from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand
import deepl
from main.i18n.utils import get_translated_field, set_translated_field, needs_translation, translate_text
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = ("Auto-generate translations for all models with __translatable_fields__ using defined translation services"
            " (i.e. DeepL, LibreTranslate, ...).")

    def handle(self, *args, **options):
        base_lang = getattr(settings, 'MODELTRANSLATION_DEFAULT_LANGUAGE', getattr(settings, 'LANGUAGE_CODE', 'en'))[:2]
        langs = [code[:2] for code, _ in settings.LANGUAGES if code[:2] != base_lang]

        model_count = 0
        updated_count = 0

        for model in apps.get_models():
            if hasattr(model, '__translatable_fields__'):
                model_count += 1
                queryset = model.objects.all()
                for obj in queryset:
                    changed = False
                    for field in obj.__translatable_fields__:
                        base_value = getattr(obj, f"{field}_{base_lang}", None)
                        if not base_value:
                            continue
                        for lang in langs:
                            target_field = f"{field}_{lang}"
                            target_value = getattr(obj, target_field, None)
                            if not target_value or target_value.strip() == "":
                                try:
                                    translated = translate_text(base_value, lang)
                                    setattr(obj, target_field, translated)
                                    changed = True
                                    self.stdout.write(f"{model.__name__} {obj.pk}: {target_field} auto-translated.")
                                except Exception as e:
                                    logger.error(f"Translation failed: {e}")
                    if changed:
                        obj.save()
                        updated_count += 1

        self.stdout.write(self.style.SUCCESS(
            f"Checked {model_count} models, updated {updated_count} objects with translated fields."
        ))
