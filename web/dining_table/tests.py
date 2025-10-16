import logging
import inspect, unittest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils.translation import override

from dining_table.models import DiningVenue, DiningTable, Seat
from main.tests.test_base import BaseTestCase


User = get_user_model()
logger = logging.getLogger(__name__)


class DiningTableTestCase(BaseTestCase):

    def test_create_dining_table(self):
        """
        create a user, create a table, increase seats at table, decrease seats at table,
        """
        logger.debug("Testing test_create_dining_table")

        # create table
        total_seats = 5
        total_seats_increase = total_seats + 3
        total_seats_decrease = total_seats_increase - 2

        dining_table = DiningTable.objects.create(
            dining_venue=self.host_venue, total_seats=total_seats)

        self.assertEqual(
            dining_table.total_seats,
            total_seats, DiningTable.objects.filter(id=dining_table.id).first().total_seats)

        self.assertEqual(Seat.objects.count_total_seats(dining_table=dining_table.id),
                         DiningTable.objects.filter(id=dining_table.id).first().total_seats)

        logger.debug(f"\n### Table was created ###"
                    f"\nID: {dining_table.id}"
                    f"\ntotal seats: {dining_table.total_seats}"
                    f"\n\n"
                    f"### DB Query ###"
                    f"\nDining_table in DB: {DiningTable.objects.filter(id=dining_table.id).first().total_seats}"
                    f"\nSeats in DB: {Seat.objects.count_total_seats(dining_table=dining_table.id)}"
                    f"\n")

        # increasing seats at dining table
        dining_table_update = DiningTable.objects.filter(id=dining_table.id).first()
        dining_table_update.total_seats = total_seats_increase
        dining_table_update.save()

        self.assertEqual(
            dining_table.total_seats,
            total_seats, DiningTable.objects.filter(id=dining_table_update.id).first().total_seats)
        self.assertEqual(Seat.objects.count_total_seats(dining_table=dining_table_update.id),
                         DiningTable.objects.filter(id=dining_table_update.id).first().total_seats,
                         'Seats in db were not deleted'
                         )

        # decrease seats at dining table
        dining_table_update = DiningTable.objects.filter(id=dining_table.id).first()
        dining_table_update.total_seats = total_seats_decrease
        dining_table_update.save()

        self.assertEqual(
            dining_table.total_seats,
            total_seats, DiningTable.objects.filter(id=dining_table_update.id).first().total_seats)
        self.assertEqual(Seat.objects.count_total_seats(dining_table=dining_table_update.id),
                         DiningTable.objects.filter(id=dining_table_update.id).first().total_seats,
                         'Seats in db were not deleted'
                         )
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    def delete_table(self):
        """
        remove table, remove seats, keep past reservations, keep present reservations
        """
        pass


class DiningTableViewTestCase(BaseTestCase):

    @override('en')
    def test_list_dining_venues_view(self):
        logger.debug("Testing list_dining_venue view")
        response = self.client.get(reverse('list-dining-venue'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, str(self.host_address.full_address))
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    @override('en')
    def test_create_dining_venue_view(self):
        logger.debug(f"Testing create_dining_venue view: host -> {self.host}")
        expected_status_code = 200

        self.client.login(**self.host_login_credentials)
        data = {
            'dining_venue': self.host_venue,
            'description': 'Venue created via test',
            'status': 0,
        }
        response = self.client.post(reverse('create-dining-venue'), data)

        self.assertEqual(response.status_code, expected_status_code, msg=f"Expected status '{expected_status_code}', got '{response.status_code}'. Errors: {DiningVenue.objects.count()}")
        self.assertTrue(DiningVenue.objects.filter(dining_venue=self.host_address).exists())
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    @override('en')
    @unittest.skip("Dining table creation view not yet implemented.")
    def test_create_dining_table_view(self):
        logger.debug("[test_create_dining_table_view] Testing create_dining_table view")
        self.client.login(**self.host_login_credentials)
        import uuid
        data = {
            'dining_venue': self.host_venue.id,
            'description': 'Test Table',
            'total_seats': 4,
            'status': 0,
        }
        logger.debug(f"[test_create_dining_table_view] get DiningVenue object {self.host_venue.id} -> {DiningVenue.objects.get(pk=self.host_venue.id)}")
        response = self.client.post(reverse('create-table'), data)

        self.assertEqual(response.status_code, 200)  # Not 204 — renders with messages
        self.assertTrue(DiningTable.objects.filter(dining_venue=self.host_venue, total_seats=4).exists())
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")

    @unittest.skip("Dining table creation view not yet implemented.")
    @override('en')
    def test_delete_dining_venue_view(self):
        logger.debug("Testing delete_dining_venue view")
        self.client.login(**self.host_login_credentials)

        # Ensure the venue is correctly linked to the host's address
        self.host_venue.dining_venue = self.host_address
        self.host_venue.save()

        url = reverse('delete-dining-venue', args=[str(self.host_venue.id)])
        response = self.client.delete(url)

        self.assertEqual(response.status_code, 204)
        self.assertFalse(DiningVenue.objects.filter(id=self.host_venue.id).exists())
        logger.info(f"SUCCESS => {inspect.currentframe().f_code.co_name}\n")
