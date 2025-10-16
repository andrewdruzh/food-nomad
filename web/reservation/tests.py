from main.tests.test_base import BaseTestCase
from reservation.models import Reservation

from django.urls import reverse


class ReservationTestCase(BaseTestCase):
    def test_create_reservation(self):
        """
        Test cases:
        - reservation can be generated
        - reservation date is according to the dinner's schedule
        - schedule is according to the dinner's schedule
        - host books his own dinner
        - dinner is overbooked
        """

        reservation_1 = Reservation.objects.create(dinner=self.dinner, guest=self.guest, message_guest="", amount_guests="3", date="")

    def test_confirm_reservation(self):
        pass

    def test_decline_reservation(self):
        pass

    def test_send_host_message(self):
        pass

    def test_send_guest_message(self):
        pass

    def test_cancel_reservation_by_guest(self):
        pass

    def test_cancel_reservation_by_host(self):
        pass