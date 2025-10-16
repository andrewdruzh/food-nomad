'''
file: reservation/managers/reservation.py
'''
import datetime
import logging
import uuid

from django.db import models
from django.db.models import ExpressionWrapper, fields, Case, Value, When, Count, Sum, F, IntegerField
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone
from django.apps import apps

from dinner.models import Dinner
from dining_table.models import Seat
from reservation.choices import ConfirmationStatus

logger = logging.getLogger(__name__)


class ReservationQuerySet(models.QuerySet):
    def get_reservation_by_id(self, reservation_id):
        return self.get(id=reservation_id)

    def filter_reservations_by_dinner(self, dinner):
        """
        dinner: takes str or Dinner instance
        """
        return self.filter(dinner=dinner)

    def filter_reservations_by_dinner_and_date(self, dinner, date):
        return self.filter_reservations_by_dinner(dinner=dinner).filter(date=date)

    def count_pending_confirmations_by_dinner_and_date(self, dinner, date):
        """
        count pending confirmations by dinner and date
        """
        reservations = self.filter_reservations_by_dinner_and_date(dinner=dinner, date=date).filter(confirmation_status=ConfirmationStatus.PENDING).count()

        return reservations

    def filter_future_reservations_by_dinner(self, dinner):
        """
        Filter reservations in the future
        """
        now = datetime.datetime.now()

        return self.filter_reservations_by_dinner(dinner=dinner).filter(date__gt=now.date())

    def filter_reservations_by_host(self, host, filter_type='all'):
        assert isinstance(filter_type, str), f"filter_type needs to be a String. {type(filter_type)} was provided instead"
        assert filter_type in ['all', 'future', 'past'], f"Possible values for 'filter_type' are 'all', 'future', 'past'"

        now = timezone.now()

        queryset =  self.filter(dinner__host=host).annotate(
            is_completed=ExpressionWrapper(
                Case(
                    When(date__lt=now, then=Value(True)),
                    default=Value(False),
                    output_field=fields.BooleanField()
                ),
                output_field=fields.BooleanField()
            )
        ).order_by('date')

        if filter_type == 'future':
            queryset = queryset.filter(date__gte=now.date())
        elif filter_type == 'past':
            queryset = queryset.filter(date__lt=now.date())

        return queryset

    def filter_reservations_by_guest(self, guest, filter_type='all'):
        """
        filter_type: options -> all, future, past
        """
        assert isinstance(filter_type, str), f"filter_type needs to be a String. {type(filter_type)} was provided instead"
        assert filter_type in ['all', 'future', 'past'], f"Possible values for 'filter_type' are 'all', 'future', 'past'"

        now = timezone.now()

        queryset = self.filter(guest=guest).annotate(
            is_completed=ExpressionWrapper(
                Case(
                    When(date__lt=now, then=Value(True)),
                    default=Value(False),
                    output_field=fields.BooleanField()
                ),
                output_field=fields.BooleanField()
            )
        ).order_by('date')

        if filter_type == 'future':
            queryset = queryset.filter(date__gte=now.date())
        elif filter_type == 'past':
            queryset = queryset.filter(date__lt=now.date())

        return queryset

    def filter_reservations_by_guest_and_dinner(self, guest, dinner, filter_type):
        if any([guest, dinner]):
            return None

        reservations = self.filter_reservations_by_guest(guest=guest, filter_type=filter_type).filter(dinner=dinner)

        if reservations.exists():
            return reservations
        else:
            return None

    def filter_reservations_by_confirmation_status_and_guest(self, guest, confirmation_status):
        """
        filters reservations by guest and confirmation status
        """
        if isinstance(confirmation_status, list):
            return self.filter(guest=guest, confirmation_status__in=confirmation_status)
        elif isinstance(confirmation_status, (str, int)):
            return self.filter(guest=guest, confirmation_status=confirmation_status)

    def filter_events_by_host_and_confirmation_status(self, host, confirmation_status):
        """
        Aggregates multiple reservations to one event, declined reservations are excluded -> confirmation_status 2
        """
        assert isinstance(confirmation_status, (int, list)), f"'confirmation_status' needs to be of instance int() or list(). {type(confirmation_status)} was provided instead."

        if isinstance(confirmation_status, int):
            confirmation_status = [confirmation_status]

        return self.filter_reservations_by_host(host=host).exclude(confirmation_status__in=confirmation_status).values('dinner', 'dinner__name', 'date', 'is_completed').annotate(
            reservation_count=Count('id'),
            guests_count=Sum(Case(
                When(confirmation_status=ConfirmationStatus.CONFIRMED, then='amount_guests'),
                default=0,
                output_field=IntegerField()
            )),
            pending_reservations=Count(Case(When(confirmation_status=ConfirmationStatus.PENDING, then=1), output_field=IntegerField())),
            total_seats=F('dinner__dining_venue__dining_table__total_seats')
        )

    def filter_future_events_by_host(self, host, confirmation_status):
        return self.filter_events_by_host_and_confirmation_status(host=host, confirmation_status=confirmation_status).filter(is_completed=False)

    def filter_unavailable_events_by_host_and_dinner(self, host, confirmation_status, dinner):
        """
        filter dinner & dates, where no seats are available
        """
        lst_unavailable_dates = []

        events = self.filter_future_events_by_host(host=host, confirmation_status=confirmation_status).filter(dinner=dinner)

        for event in events:
            if event.get('guests_count') >= event.get('total_seats'):
                lst_unavailable_dates.append(event.get('date'))

        return lst_unavailable_dates

    def filter_seats_reserved_by_dinner_date(self, dinner, date):
        """
        # todo: not in use
        Return Instance: 'Dinner'
        """
        if not date:
            date = datetime.date.today()
        elif dinner is None:
            return None

        assert any([isinstance(date, str), isinstance(date, datetime.date)]), f"date has to be of instance 'datetime.date' or string. '{type(date)}' was provided!"

        try:
            reservations = self.filter(dinner=dinner, date=date)

            return [reservation.seat_reservation for reservation in reservations]
        except ObjectDoesNotExist:
            return None

    def filter_seats_available_by_dinner_date(self, dinner, date):
        """
        Filters available seats according to events and dates

        Returns Instance: 'Seats'
        """

        # Ensure 'dinner' is an instance of Dinner
        if not isinstance(dinner, Dinner):
            assert any([isinstance(dinner, str), isinstance(dinner, uuid.UUID)]), \
                f"Dinner has to be of instance String, UUID, or Dinner. {type(dinner)} was provided!"
            try:
                dinner = Dinner.objects.get(id=dinner)
            except Dinner.DoesNotExist:
                raise ValueError(f"Dinner with ID {dinner} does not exist.")

        # Ensure 'date' is an instance of datetime.date
        if isinstance(date, str):
            if date == "":
                raise ValueError(f"Date cannot be an empty string. Please correct date format YYYY-MM-DD.")
            try:
                date = datetime.datetime.strptime(date, '%Y-%m-%d').date()
            except ValueError:
                raise ValueError(f"Date string '{date}' is not in the correct format YYYY-MM-DD.")
        assert isinstance(date,
                          datetime.date), f"Date has to be of instance 'datetime.date' or string. '{type(date)}' was provided!"

        try:
            SeatReservation = apps.get_model(app_label='reservation',
                                             model_name='SeatReservation')  # import SeatReservation model with get_model function to avoid circular imports.

            reservations = self.filter_reservations_by_dinner_date(dinner=dinner, date=date)
            seat_reservations = SeatReservation.objects.filter(reservation_id__in=reservations)
            reserved_seat_ids = seat_reservations.values_list('seat_id', flat=True)

            seats_available = Seat.objects.filter_seats_all_by_dinner(dinner=dinner).exclude(id__in=reserved_seat_ids)

            return seats_available
        except Exception as err:
            logger.error(f"An error occurred: {err}")
            raise

    def filter_reservations_by_dinner_date(self, dinner, date):
        try:
            return self.filter_reservations_by_dinner(dinner=dinner).filter(date=date)
        except ObjectDoesNotExist:
            return None

    def get_count_seats_by_dinner_date(self, dinner, date):
        """
        Returns the count of total seats, available seats and reserved seats
        """
        count_seats_total = Seat.objects.filter_seats_all_by_dinner(dinner=dinner).count()
        count_seats_available = self.filter_seats_available_by_dinner_date(dinner=dinner, date=date).count()  # ok
        count_seats_reserved = count_seats_total - count_seats_available

        return count_seats_total, count_seats_available, count_seats_reserved


class ReservationManager(models.Manager):
    def get_queryset(self):
        return ReservationQuerySet(self.model, using=self._db)

    def get_reservation_by_id(self, reservation_id=None):
        return self.get_queryset().get_reservation_by_id(reservation_id=reservation_id)

    def filter_reservations_by_guest(self, guest, filter_type='all'):
        return self.get_queryset().filter_reservations_by_guest(guest=guest, filter_type=filter_type)

    def filter_reservations_by_dinner_and_date(self, dinner=None, date=None):
        return self.get_queryset().filter_reservations_by_dinner_and_date(dinner=dinner, date=date)

    def filter_seats_reserved_by_dinner_date(self, dinner=None, date=None):
        return self.get_queryset().filter_seats_reserved_by_dinner_date(dinner=dinner, date=date)

    def filter_reservations_by_confirmation_status_and_guest(self, guest, confirmation_status):
        return self.get_queryset().filter_reservations_by_confirmation_status_and_guest(guest=guest, confirmation_status=confirmation_status)

    def filter_reservations_by_host(self, host, filter_type):
        return self.get_queryset().filter_reservations_by_host(host=host, filter_type=filter_type)

    def get_count_seats_by_dinner_date(self, dinner=None, date=None):
        return self.get_queryset().get_count_seats_by_dinner_date(dinner=dinner, date=date)

    def filter_reservations_by_dinner(self, dinner=None):
        return self.get_queryset().filter_reservations_by_dinner(dinner=dinner)

    def filter_future_reservations_by_dinner(self, dinner=None):
        return self.get_queryset().filter_future_reservations_by_dinner(dinner=dinner)

    def filter_reservations_by_dinner_date(self, dinner=None, date=None):
        return self.get_queryset().filter_reservations_by_dinner_date(dinner=dinner, date=date)
    
    def filter_seats_available_by_dinner_date(self, dinner=None, date=None):
        return self.get_queryset().filter_seats_available_by_dinner_date(dinner=dinner, date=date)

    def filter_events_by_host_and_confirmation_status(self, host=None, confirmation_status=[]):
        return self.get_queryset().filter_events_by_host_and_confirmation_status(host=host, confirmation_status=confirmation_status)

    def filter_future_events_by_host(self, host=None):
        return self.get_queryset().filter_future_events_by_host(host=host)

    def filter_unavailable_events_by_host_and_dinner(self, host=None, confirmation_status=[], dinner=None):
        return self.get_queryset().filter_unavailable_events_by_host_and_dinner(host=host, confirmation_status=confirmation_status, dinner=dinner)

    def count_pending_confirmations_by_dinner_and_date(self, dinner=None, date=None):
        return self.get_queryset().count_pending_confirmations_by_dinner_and_date(dinner=dinner, date=date)

    def filter_reservations_by_guest_and_dinner(self, guest=None, dinner=None, filter_type='all'):
        return self.get_queryset().filter_reservations_by_guest_and_dinner(guest=guest, dinner=dinner, filter_type=filter_type)
