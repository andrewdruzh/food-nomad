"""
file: dining_venue/managers/dinner_schedule.py
"""
from datetime import date
from django.db import models
from django.core.exceptions import ObjectDoesNotExist


class DinnerScheduleQuerySet(models.QuerySet):
    def get_schedule_from_reservation(self, reservation):
        return self.get(dinner=reservation.dinner.id, weekday=reservation.date.weekday())

    def get_schedule_by_dinner_and_weekday(self, dinner=None, weekday=None):
        """
        Get dinner schedule by dinner and weekday
        """
        try:
            return self.get(dinner=dinner, weekday=weekday)
        except ObjectDoesNotExist:
            return None

    def delete_schedule_from_dinner_and_weekday(self, dinner=None, weekday=None):
        if isinstance(weekday, list):
            items = self.filter(dinner=dinner, weekday__in=weekday)
            if items:
                items.delete()
                return items, 0
            else:
                return None
        elif isinstance(weekday, int):
            try:
                item = self.get_schedule_by_dinner_and_weekday(dinner=dinner, weekday=weekday)
                item.delete()
                return item, 0
            except ObjectDoesNotExist:
                return None
        else:
            return None


class DinnerScheduleManager(models.Manager):
    def get_queryset(self):
        return DinnerScheduleQuerySet(self.model, using=self._db)

    def get_schedule_from_reservation(self, reservation_instance):
        return self.get_queryset().get_schedule_from_reservation(reservation=reservation_instance)

    def get_schedule_by_dinner_and_weekday(self, dinner_id, weekday):
        """
        Expects an integer representation of a weekday 1 representing Monday, 7 representing Sunday
        """
        return self.get_queryset().get_schedule_by_dinner_and_weekday(dinner=dinner_id, weekday=weekday)

    def delete_schedule_from_dinner_and_weekday(self, dinner_id, weekday):
        return self.get_queryset().delete_schedule_from_dinner_and_weekday(dinner=dinner_id, weekday=weekday)
