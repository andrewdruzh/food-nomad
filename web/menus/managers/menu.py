"""
file: managers/menu.py

Custom model managers
"""


from django.db import models
from django.db.models import Q
from django.core.exceptions import ObjectDoesNotExist


class MenuQuerySet(models.QuerySet):
    def get_by_id(self, menu_id=None):
        try:
            return self.get(id=menu_id)
        except ObjectDoesNotExist:
            return None

    def filter_by_name(self, query=None):
        try:
            return self.filter(name=query)
        except ObjectDoesNotExist:
            return

    def filter_by_creator(self, user_id=None):
        try:
            return self.filter(creator=user_id)
        except ObjectDoesNotExist:
            return None

    def filter_public_menus(self):
        return self.filter(public=True)

    def filter_user_and_public_menus(self, user_id=None):
        try:
            result = self.filter(Q(creator=user_id) | Q(public=True)).order_by("public", "name")
            return result
        except ObjectDoesNotExist:
            return


class MenuManager(models.Manager):
    def get_queryset(self):
        return MenuQuerySet(self.model, using=self._db)

    def filter_by_name(self, query=None):
        return self.get_queryset().filter_by_name(query=query)

    def filter_by_creator(self, user_id=None):
        return self.get_queryset().filter_by_creator(user_id=user_id)

    def filter_public_menus(self):
        return self.get_queryset().filter_public_menus()

    def filter_user_and_public_menus(self, user_id=None):
        return self.get_queryset().filter_user_and_public_menus(user_id=user_id)

    def get_by_id(self, menu_id=None):
        return self.get_queryset().get_by_id(menu_id=menu_id)
