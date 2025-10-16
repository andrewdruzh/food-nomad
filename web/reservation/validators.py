from django.core.exceptions import ValidationError
from django.apps import apps


def validate_guest_count(reservation):
    """
    makes sure, that an event cannot be overbooked. The amount of total seats has to be equal or less than the available seats.
    """
    Reservation = apps.get_model('reservation', 'Reservation')  # import Reservation model with get_model function to avoid circular imports.

    count_seats_total, count_seats_available, count_seats_reserved = Reservation.objects.get_count_seats_by_dinner_date(dinner=reservation.dinner.id, date=reservation.date)

    if int(reservation.amount_guests) > count_seats_available:
        raise ValidationError(f'The number of guests ({reservation.amount_guests}) exceeds the available seats ({count_seats_available}).')
