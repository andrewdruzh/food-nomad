from django.apps import AppConfig
from django.db.models.signals import post_save


class DiningTableConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'dining_table'

    def ready(self):
        from dining_table.models import DiningTable
        from dining_table.signals import create_seats

        post_save.connect(create_seats, sender=DiningTable)
