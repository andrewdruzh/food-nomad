import uuid

from django.db import models
from django.core.exceptions import ObjectDoesNotExist


class SeatQuerySet(models.QuerySet):
    def count_total_seats(self, dining_table):
        try:
            return self.filter(dining_table=dining_table).count()
        except ObjectDoesNotExist:
            return None

    def count_available_seats(self, dining_table):
        # todo: not finished
        try:
            return self.filter(dining_table=dining_table).count()
        except ObjectDoesNotExist:
            return None

    def count_reserved_seats(self, dining_table):
        try:
            return self.count_total_seats(dining_table=dining_table) - self.count_available_seats(dining_table=dining_table)
        except ObjectDoesNotExist:
            return None

    def filter_seats_all_by_dinner(self, dinner):
        try:
            if isinstance(dinner, (str, uuid.UUID)):
                from dinner.models import Dinner
                dinner = Dinner.objects.get_dinner_by_id(dinner_id=dinner)

            dining_tables = dinner.dining_venue.dining_table.all()

            return self.filter(dining_table__in=dining_tables)

        except ObjectDoesNotExist:
            return None


class SeatManager(models.Manager):
    def get_queryset(self):
        return SeatQuerySet(self.model, using=self._db)

    def count_total_seats(self, dining_table=None):
        return self.get_queryset().count_total_seats(dining_table=dining_table)

    def count_available_seats(self, dining_table=None):
        return self.get_queryset().count_available_seats(dining_table=dining_table)

    def count_reserved_seats(self, dining_table=None):
        return self.get_queryset().count_reserved_seats(dining_table=dining_table)

    def filter_seats_all_by_dinner(self, dinner=None):
        return self.get_queryset().filter_seats_all_by_dinner(dinner=dinner)
