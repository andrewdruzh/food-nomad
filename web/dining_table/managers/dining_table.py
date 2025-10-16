'''
file: dining_venue/managers/dining_table.py
'''

from django.db import models
from django.core.exceptions import ObjectDoesNotExist


class DiningTableQuerySet(models.QuerySet):
    def get_dining_table_by_id(self, dining_table_id):
        try:
            return self.get(id=dining_table_id)
        except ObjectDoesNotExist:
            return None

    def filter_dining_tables_by_venue(self, dining_venue_id):
        try:
            return self.filter(dining_venue=dining_venue_id)
        except ObjectDoesNotExist:
            return None


class DiningTableManager(models.Manager):
    def get_queryset(self):
        return DiningTableQuerySet(self.model, using=self._db)

    def get_dining_venue_by_id(self, dining_table_id):
        return self.get_queryset().get_dining_table_by_id(dining_table_id=dining_table_id)

    def filter_dining_tables_by_venue(self, dining_venue_id):
        return self.get_queryset().filter_dining_tables_by_venue(dining_venue_id=dining_venue_id)
