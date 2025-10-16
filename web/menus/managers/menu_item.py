from django.db import models
from django.core.exceptions import ObjectDoesNotExist
import logging

logger = logging.getLogger(__name__)


class MenuItemQuerySet(models.QuerySet):
    def filter_by_menu(self, menu_id):
        try:
            return self.filter(menu=menu_id)
        except ObjectDoesNotExist:
            return None

    def filter_by_dinner(self, dinner_id):
        from dinner.models import Dinner

        if not dinner_id or dinner_id is None:
            logger.debug(f"No dinner instance to return, {dinner_id}")
            return

        dinner = Dinner.objects.get_dinner_by_id(dinner_id=dinner_id)

        if dinner:
            menu = dinner.dining_menu.first()  # todo: only filters first of possibly many
            logger.debug(f"logging menu: {menu}")
        else:
            return None

        try:
            logger.debug("yesssss")
            return menu.menu_item.all()
        except ObjectDoesNotExist:
            return None


class MenuItemManager(models.Manager):
    def get_queryset(self):
        return MenuItemQuerySet(self.model, using=self._db)

    def filter_by_menu(self, menu_id=None):
        return self.get_queryset().filter_by_name(menu_id=menu_id)

    def filter_by_dinner(self, dinner_id=None):
        return self.get_queryset().filter_by_dinner(dinner_id=dinner_id)
