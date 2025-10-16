'''
file: reservattion/managers/seat_reservation.py
'''

from django.db import models
from django.apps import apps
import logging

logger = logging.getLogger(__name__)


class SeatReservationQuerySet(models.QuerySet):
    def get_seat_reservation_by_id(self, id):
        return self.get(id=id)

    def filter_seats_reserved_by_reservation(self, reservation):
        Reservation = apps.get_model(app_label="reservation", model_name="Reservation")

        if isinstance(reservation, (list, tuple, set)):
            try:
                seats = self.filter(reservation__in=reservation)
                return seats
            except Exception as err:
                logger.error(f"Error in QuerySet 'filter_seats_reserved_by_reservation': {err}")
                raise
        elif isinstance(reservation, (Reservation, str)):
            try:
                seats = self.filter(reservation=reservation)
                return seats
            except Exception as err:
                logger.error(f"Error in QuerySet 'filter_seats_reserved_by_reservation': {err}")
                raise


class SeatReservationManager(models.Manager):
    def get_queryset(self):
        return SeatReservationQuerySet(self.model, using=self._db)

    def get_reservation_by_id(self, reservation_id):
        return self.get_queryset().get_seat_reservation_by_id(id=reservation_id)

    def filter_seats_reserved_by_reservation(self, reservation=None):
        return self.get_queryset().filter_seats_reserved_by_reservation(reservation=reservation)
