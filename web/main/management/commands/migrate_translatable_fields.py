from django.core.management.base import BaseCommand
from django.apps import apps
from django.conf import settings
from django.db import connection

class Command(BaseCommand):
    help = "Copy original field values into default language translation fields for all models using __translatable_fields__"

    def handle(self, *args, **options):
        default_lang = getattr(settings, 'MODELTRANSLATION_DEFAULT_LANGUAGE', getattr(settings, 'LANGUAGE_CODE', 'en'))[:2]
        model_count = 0
        updated_count = 0

        for model in apps.get_models():
            if hasattr(model, '__translatable_fields__'):
                model_count += 1
                table = model._meta.db_table
                pk_name = model._meta.pk.name

                fields_to_copy = []
                for field in model.__translatable_fields__:
                    fields_to_copy.append(field)
                    fields_to_copy.append(f"{field}_{default_lang}")

                with connection.cursor() as cursor:
                    cursor.execute(
                        f"SELECT {pk_name}, {', '.join(fields_to_copy)} FROM {table}"
                    )
                    rows = cursor.fetchall()

                for row in rows:
                    pk = row[0]
                    obj = model.objects.get(pk=pk)
                    changed = False
                    for idx, field in enumerate(model.__translatable_fields__):
                        orig_value = row[1 + idx * 2]
                        lang_value = row[2 + idx * 2]
                        lang_field = f"{field}_{default_lang}"
                        if orig_value and (not lang_value or lang_value == ''):
                            setattr(obj, lang_field, orig_value)
                            changed = True
                            self.stdout.write(f"{model.__name__} {obj.pk}: Set {lang_field} to original '{field}' value.")
                    if changed:
                        obj.save()
                        updated_count += 1

        self.stdout.write(self.style.SUCCESS(
            f"Checked {model_count} models, updated {updated_count} objects with default language data."
        ))
