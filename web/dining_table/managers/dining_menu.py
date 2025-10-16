'''
file: dining_venue/managers/dinner.py
'''

from django.db import models
from django.core.exceptions import ObjectDoesNotExist


class DiningMenuQuerySet(models.QuerySet):

    def get_dining_menu_by_id(self, pk):
        return self.get(id=pk)

    def filter_dining_menu_by_dinner(self, pk):
        try:
            return self.filter(dinner=pk)
        except ObjectDoesNotExist as err:
            return None


class DiningMenuManager(models.Manager):
    def get_queryset(self):
        return DiningMenuQuerySet(self.model, using=self._db)

    def filter_dining_menu_by_dinner(self, dinner_id):
        return self.get_queryset().filter_dining_menu_by_dinner(pk=dinner_id)
