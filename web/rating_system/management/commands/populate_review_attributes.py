"""
file: management/commands/populate_review_attributes.py
"""
from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand
from rating_system.models import ReviewAttribute

REVIEW_ATTRIBUTES = getattr(settings, 'REVIEW_ATTRIBUTES', None)


class Command(BaseCommand):
    help = 'Populate ReviewAttribute model with predefined attributes and delete any that are not in the dictionary'

    def handle(self, *args, **options):
        if REVIEW_ATTRIBUTES is None:
            self.stdout.write(self.style.ERROR("No variable called 'REVIEW_ATTRIBUTES' found in settings.py"))
            return

        existing_attributes = set(
            ReviewAttribute.objects.values_list('name', 'content_type__app_label', 'content_type__model'))
        review_attributes_set = set()

        for item in REVIEW_ATTRIBUTES:
            try:
                content_type = ContentType.objects.get(model=item['content_type']['model'],app_label=item['content_type']['app_label'])
                # Add the current attribute to the set of attributes from settings
                review_attributes_set.add((item['attribute'], item['content_type']['app_label'], item['content_type']['model']))

                # Update or create the ReviewAttribute
                ReviewAttribute.objects.update_or_create(
                    name=item['attribute'],
                    content_type=content_type,
                    defaults={
                        'description': item['description'],
                        'is_textual': item.get('is_textual', False),  # You can set this based on your logic
                        'is_host': item.get('is_host', False),  # You can set this based on your logic
                    }
                )
            except ContentType.DoesNotExist:
                self.stdout.write(self.style.ERROR(
                    f"ContentType for model '{item['content_type']['model']}' in app '{item['content_type']['app_label']}' does not exist"
                ))
                continue

        # Find attributes in the database that are not in the REVIEW_ATTRIBUTES
        attributes_to_delete = existing_attributes - review_attributes_set

        # Delete these attributes from the database
        if attributes_to_delete:
            for name, app_label, model in attributes_to_delete:
                content_type = ContentType.objects.get(model=model, app_label=app_label)
                ReviewAttribute.objects.filter(name=name, content_type=content_type).delete()
                self.stdout.write(self.style.WARNING(f"Deleted ReviewAttribute: {name}, ContentType: {content_type}"))

        self.stdout.write(
            self.style.SUCCESS('Successfully populated ReviewAttribute model and removed any unused attributes'))
