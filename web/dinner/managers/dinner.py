'''
file: dinner/managers/dinner.py
'''

import datetime
from django.core.exceptions import ObjectDoesNotExist
from django.db import models
from django.db.models.functions import ExtractMonth, ExtractDay, Concat
from django.db.models import Value, CharField
from uuid import UUID
import calendar
import logging

from reservation.choices import ConfirmationStatus

logger = logging.getLogger(__name__)


class DinnerQuerySet(models.QuerySet):
    def get_dinner_by_id(self, dinner_id: UUID = None):
        try:
            return self.get(id=dinner_id)
        except ObjectDoesNotExist:
            return None

    def has_permissions(self, dinner_id: UUID = None, user=None):
        if all([dinner_id is not None,
                user is not None]):
            return self.filter(host=user, id=dinner_id).exists()

        return False

    def filter_dinner_by_user(self, user):
        return self.filter(host=user)

    def filter_dinner_days(self, dinner_id):
        try:
            qry_dinner_days = self.get_dinner_by_id(dinner_id=dinner_id).schedule.all()
            return [date.weekday for date in qry_dinner_days]
        except ObjectDoesNotExist:
            return None

    def filter_not_available_dinner_days(self, dinner_id):
        try:
            qry_dinner_days = self.filter_dinner_days(dinner_id=dinner_id)
            return [date for date in range(1, 8) if date not in qry_dinner_days]
        except ObjectDoesNotExist:
            return None

    def filter_seats_all_by_dinner(self, dinner_id):
        """
        user address
        dining venue --> dinner
        dining table
        seat
        """
        raise Exception("the QuerySet 'filter_seats_all_by_dinner' is not implemented")

    def count_total_seats(self, dinner_id: str = None):
        dinner = self.get_dinner_by_id(dinner_id=dinner_id)
        return sum([dt.seat.count() for dt in dinner.dining_venue.dining_table.all()])

    def filter_all_pictures_of_dinner(self, pk: str = None) -> "tuple of lists":
        """
        returns a list of all dinner, menu und course pictures
        """
        dinner = self.get_dinner_by_id(pk)
        menus = dinner.dining_menu.all()
        course_pictures = []

        for menu in menus:
            menu_pictures = menu.menupicture_set.all()

            for course in menu.menu_item.all():
                course_pictures += course.coursepicture_set.all()

        dinner_images = [img for img in dinner.dinnerpicture_set.all()]
        menu_images = []
        course_images = []

        try:
            for pic in menu_pictures:
                menu_images.append(pic)
        except UnboundLocalError as err:
            logger.info(f"No menu pictures found -> {err}")

        try:
            for pic in course_pictures:
                course_images.append(pic)
        except UnboundLocalError as err:
            logger.info(f"No course pictures found -> {err}")

        all_images = dinner_images + menu_images + course_images

        return all_images, dinner_images, menu_images, course_images

    def filter_active_dinners(self):
        try:
            dinners = self.filter(status=1).order_by("updated_at")

            return dinners

        except Exception as e:
            return None

    def filter_confirmed_reservations_by_dinner(self, dinner):
        now = datetime.datetime.now()

        reservations = dinner.reservations.filter(
            date__gte=now,
            confirmation_status=ConfirmationStatus.CONFIRMED
        ).annotate(
            month=ExtractMonth('date'),
            day=ExtractDay('date'),
            full_month=Value('', output_field=CharField()),  # Placeholder for full_month to be set in the loop
            month_day=Concat(
                ExtractMonth('date'),
                Value('-'),
                ExtractDay('date'),
                output_field=CharField()
            )
        ).order_by('date')

        for res in reservations:
            res.full_month = calendar.month_name[res.month]

        # Group reservations by month and day
        grouped_reservations = {}
        for res in reservations:
            month_key = res.full_month
            day_key = res.day
            if month_key not in grouped_reservations:
                grouped_reservations[month_key] = {}
            if day_key not in grouped_reservations[month_key]:
                grouped_reservations[month_key][day_key] = []
            grouped_reservations[month_key][day_key].append(res)

        return grouped_reservations

    def filter_all_tags(self, dinner):
        course_tags = [tag for course in dinner.diningmenu.first().menu.menuitem.all() for tag in course.tags.names()]

        return course_tags


class DinnerManager(models.Manager):
    def get_queryset(self):
        return DinnerQuerySet(self.model, using=self._db)

    def get_dinner_by_id(self, dinner_id):
        return self.get_queryset().get_dinner_by_id(dinner_id=dinner_id)

    def has_permissions(self, dinner_id=None, user=None):
        return self.get_queryset().has_permissions(dinner_id=dinner_id, user=user)

    def filter_dinner_days(self, dinner_id):
        return self.get_queryset().filter_dinner_days(dinner_id=dinner_id)

    def filter_not_available_dinner_days(self, dinner_id):
        return self.get_queryset().filter_not_available_dinner_days(dinner_id=dinner_id)

    def filter_dinner_by_user(self, user):
        return self.get_queryset().filter_dinner_by_user(user=user)

    def filter_seats_all_by_dinner(self, dinner_id):
        return self.get_queryset().filter_seats_all_by_dinner(dinner_id=dinner_id)

    def count_total_seats(self, dinner_id):
        return self.get_queryset().count_total_seats(dinner_id=dinner_id)

    def filter_all_pictures_of_dinner(self, dinner_id):
        return self.get_queryset().filter_all_pictures_of_dinner(pk=dinner_id)

    def filter_active_dinners(self):
        return self.get_queryset().filter_active_dinners()

    def filter_confirmed_reservations_by_dinner(self, dinner=None):
        return self.get_queryset().filter_confirmed_reservations_by_dinner(dinner=dinner)

    def filter_all_tags(self, dinner=None):
        return self.get_queryset().filter_all_tags(dinner=dinner)
