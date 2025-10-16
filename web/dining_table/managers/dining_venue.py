'''
file: dining_venue/managers/dining_venue.py
'''

from django.db import models
from django.core.exceptions import ObjectDoesNotExist


class DiningVenueQuerySet(models.QuerySet):
    def get_dining_venue_by_id(self, dining_venue_id):
        try:
            return self.get(id=dining_venue_id)
        except ObjectDoesNotExist:
            return None

    def filter_dining_venues_by_user(self, user_id=None):
        from dining_table.models import Status

        try:
            dining_venues = self.filter(dining_venue__email=user_id, status=Status.ACTIVE)

            return dining_venues
        except ObjectDoesNotExist:
            return None

    def get_home_address_by_user(self, user_id=None):
        from dining_table.models import Status

        try:
            address = self.filter(dining_venue__email=user_id, status=Status.ACTIVE).select_related('dining_venue').get(dining_venue__address_type='h')
            return address
        except ObjectDoesNotExist:
            return None

    def get_dining_venue_by_dinner(self, dinner_id=None):
        try:
            return self.get(diningvenue__dinner=dinner_id) # todo: finish this reverse lookup
        except ObjectDoesNotExist:
            return None

    def count_all_seats(self, dining_venue_id=None):
        """
        Iterates over all tables and counts seats
        """
        try:
            dining_venue = self.get_dining_venue_by_id(dining_venue_id=dining_venue_id)

            return sum([dt.seat.count() for dt in dining_venue.dining_table.all()])
        except ObjectDoesNotExist as err:
            return None

    def get_address_by_dining_venue(self, dining_venue_id=None):
        return self.get_dining_venue_by_id(dining_venue_id=dining_venue_id)  # todo: finish logic and find out, what you wanted in the first place :-D

    def is_dining_venue(self, address_id=None):
        # Returns True or False if is active. All other status return False
        try:
            status = int(self.get(dining_venue=address_id).status)
            if status == 1:
                return True
            else:
                return False
        except ObjectDoesNotExist:
            return False

    def is_owner_of_dining_venue(self, dining_venue_id=None, user_id=None):
        if dining_venue_id is not None or user_id is not None:
            return self.filter(dining_venue__email=user_id, dining_venue=dining_venue_id).exists()

        return False


class DiningVenueManager(models.Manager):
    def get_queryset(self):
        return DiningVenueQuerySet(self.model, using=self._db)

    def get_dining_venue_by_id(self, dining_venue_id):
        return self.get_queryset().get_dining_venue_by_id(dining_venue_id=dining_venue_id)

    def get_dining_venue_by_dinner(self, dinner_id):
        return self.get_queryset().get_dining_venue_by_dinner(dinner_id=dinner_id)

    def filter_dining_venues_by_user(self, user_id):
        return self.get_queryset().filter_dining_venues_by_user(user_id=user_id)

    def get_home_address_by_user(self, user_id):
        return self.get_queryset().get_home_address_by_user(user_id=user_id)

    def is_dining_venue(self, address_id):
        return self.get_queryset().is_dining_venue(address_id=address_id)

    def count_all_seats(self, dining_venue_id):
        return self.get_queryset().count_all_seats(dining_venue_id=dining_venue_id)

    def is_owner_of_dining_venue(self, dining_venue_id, user_id):
        return self.get_queryset().is_owner_of_dining_venue(dining_venue_id=dining_venue_id, user_id=user_id)

    def get_address_by_dining_venue(self, dining_venue_id):
        return self.get_queryset().get_address_by_dining_venue(dining_venue_id=dining_venue_id)
