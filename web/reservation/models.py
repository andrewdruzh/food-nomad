from django.conf import settings
from django.contrib.contenttypes.fields import GenericRelation
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
import logging

# import models
from dining_table.models import Seat
from dinner.models import Dinner
from main.models import UUIDBaseModel
from messaging.models import GroupChatRoom, IndividualChatRoom
from rating_system.models import Review

# import managers & validators
from reservation.managers.reservation import ReservationManager
from reservation.managers.seat_reservation import SeatReservationManager
from reservation.validators import validate_guest_count
from reservation.choices import ConfirmationStatus

logger = logging.getLogger(__name__)


class Reservation(UUIDBaseModel):
    class PaymentMethods(models.IntegerChoices):
        CREDITCARD = 0, _('credit card')
        APPLEPAY = 1, _('apple pay')
        CASH = 2, _('cash')

    guest = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    dinner = models.ForeignKey(Dinner, on_delete=models.CASCADE, related_name='reservations')

    message_guest = models.CharField(max_length=500,
                                     verbose_name=_('personal message'),
                                     default="",
                                     help_text=_('Write something about yourself. Why are you interested in this event. What are you expecting.'),
                                     )

    message_host = models.CharField(max_length=500,
                                    verbose_name=_('welcome text'),
                                    default="",
                                    help_text=_(
                                        'Write something nice to welcome your guest.')
                                    )

    amount_guests = models.PositiveSmallIntegerField(default=1, null=True, blank=True)
    seat_reservation = models.ManyToManyField(Seat, blank=True, verbose_name=_('your seat'), help_text=_('choose your seat'), through='SeatReservation', related_name='seat_reservation')  # if seat gets deleted, reservation shall remain
    date = models.DateField(verbose_name=_('event date'), help_text=_('date of the event'))
    from_hour = models.TimeField(verbose_name=_('reservation from hour'))
    to_hour = models.TimeField(null=True, blank=True, verbose_name=_('reservation to hour'))

    net_price = models.PositiveSmallIntegerField(verbose_name=_('net price'), blank=True)
    tips = models.PositiveSmallIntegerField(verbose_name=_('tips'), help_text=_('offer your host a coffee'), blank=True, default=0)
    nomad_fee = models.PositiveSmallIntegerField(verbose_name=_('service fee'), help_text=_('thanks for choosing food nomad'), blank=True)
    vat = models.PositiveSmallIntegerField(verbose_name=_('vat'), blank=True)

    review = GenericRelation(Review)

    confirmation_status = models.PositiveSmallIntegerField(choices=ConfirmationStatus.choices, default=ConfirmationStatus.PENDING)
    #attended = models.BooleanField(default=False)  # todo: You might set this manually or through some check-in process
    paid = models.BooleanField(default=0, blank=True)
    payment_method = models.PositiveSmallIntegerField(choices=PaymentMethods.choices, blank=True, null=True) # todo: remove blankable & nullable

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    canceled_at = models.DateTimeField(blank=True, null=True)

    objects = ReservationManager()

    def __str__(self):
        return f"{self.date}_{self.dinner.name}_{self.guest.full_name}"

    def save(self, *args, **kwargs):
        old_instance = Reservation.objects.filter(pk=self.pk).first()

        # If the status changes to non-pending, and we are not in development, prevent changes
        if old_instance and old_instance.confirmation_status != ConfirmationStatus.PENDING and settings.ENVIRONMENT != 'dev':
            raise ValueError("Field 'ConfirmationStatus' is immutable and cannot be changed after confirmation.")

        super().save(*args, **kwargs)

        IndividualChatRoom.objects.filter(dinner=self.dinner, guest=self.guest, reservation__isnull=True).update(reservation=self)

        confirmed_reservations = Dinner.objects.filter_confirmed_reservations_by_dinner(dinner=self.dinner)

        if len(confirmed_reservations) >= 2:
            group_chat, created = GroupChatRoom.objects.get_or_create(
                host=self.dinner.host,
                dinner=self.dinner,
                schedule=self.date,
            )
            group_chat.reservations.set(confirmed_reservations)
            group_chat.reservations.add(self)

    @property
    def count_available_seats(self):
        count_seats_total, count_seats_available, count_seats_reserved = Reservation.objects.get_count_seats_by_dinner_date(dinner=self.dinner.pk, date=self.date)

        return count_seats_available

    @property
    def can_review(self):
        # todo: debug if .exists() works here
        can_review = False

        if self.date < timezone.now().date() and not self.review.exists():
            can_review = True

        can_review = (self.date < timezone.now().date() and self.review)

        return can_review

    @property
    def has_review(self):
        # todo: debug if .exists() works here
        if self.review.exists():
            return True
        else:
            return False

    @property
    def total_seats(self):
        count_seats_total, count_seats_available, count_seats_reserved = Reservation.objects.get_count_seats_by_dinner_date(
            dinner=self.dinner.pk, date=self.date)

        return count_seats_total

    @property
    def count_reserved_seats(self):
        # todo: does this work?
        count_seats_total, count_seats_available, count_seats_reserved = Reservation.objects.get_count_seats_by_dinner_date(
            dinner=self.dinner.pk, date=self.date)

        return count_seats_reserved

    def count_pending_reservations(self):
        pending_reservations = Reservation.objects.count_pending_confirmations_by_dinner_and_date(dinner=self.dinner, date=self.date)

        return pending_reservations


class SeatReservation(UUIDBaseModel):
    class SeatReservationStatus(models.IntegerChoices):
        AVAILABLE = 0, _('available')
        RESERVED = 1, _('reserved')
        BLOCKED = 2, _('blocked')

    reservation = models.ForeignKey(Reservation, on_delete=models.CASCADE, related_name='reservation')
    seat = models.ForeignKey(Seat, on_delete=models.CASCADE, related_name='seat')
    status = models.PositiveSmallIntegerField(choices=SeatReservationStatus.choices, blank=True, default=1)

    objects = SeatReservationManager()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['reservation', 'seat'],
                name='unique_seat_reservation_per_reservation'
            ),
        ]
        verbose_name = _('seat reservation')

    def __str__(self):
        return f"{self.reservation.date}_{self.reservation.dinner.name}_Seat: {self.seat.nr}"

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def clean(self):
        validate_guest_count(reservation=self.reservation)
        super().clean()
