# django packages
import datetime
import logging
import sys

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.sites.models import Site
from django.test import TestCase, Client

# import models
from courses.models import Course
from dining_table.models import DiningTable
from dinner.models import Dinner, DinnerSchedule, DiningVenue
from menus.models import Menu, MenuItem
from reservation.models import Reservation
from user_profile.models.user_addresses import UserAddress

User = get_user_model()


class BaseTestCase(TestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        logger = logging.getLogger()
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(logging.DEBUG)
        if not any(isinstance(h, logging.StreamHandler) for h in logger.handlers):
            logger.addHandler(handler)
        logger.setLevel(logging.DEBUG)

    @classmethod
    def setUpTestData(cls):
        """
        Base setup for unittest cases
        """

        cls.site_1 = Site.objects.update_or_create(id=settings.SITE_ID,defaults={
                "domain": "localhost:8000",
                "name": "localhost:8000"
            }
        )

        cls.client = Client(headers={'HTTP_HOST': 'localhost'})

        # create user credentials
        cls.host_login_credentials = {'email': 'test-host@testuser.com', 'password': '12345'}
        cls.guest_login_credentials = {'email': 'test-guest@testuser.com', 'password': '12345'}
        cls.fake_user_login_credentials = {'email': 'mock.user@testuser.com', 'password': '12345'}
        cls.admin_user_login_credentials = {'email': 'michael@testuser.com', 'password': '12345'}
        cls.author_user_login_credentials = {'email': 'veronica@testuser.com', 'password': '12345'}

        # create user
        cls.host = User.objects.create_user(email=cls.host_login_credentials.get("email"), first_name="host", last_name="nomad", password=cls.host_login_credentials.get('password'))
        cls.guest = User.objects.create_user(email=cls.guest_login_credentials.get("email"), first_name="guest", last_name="nomad", password=cls.guest_login_credentials.get('password'))
        cls.fake_user = User.objects.create_user(email=cls.fake_user_login_credentials.get("email"), first_name="fake", last_name="user", password=cls.fake_user_login_credentials.get('password'))
        cls.author_user = User.objects.create_user(email=cls.author_user_login_credentials.get("email"), first_name="author", last_name="user", password=cls.author_user_login_credentials.get('password'))
        cls.admin_user = User.objects.create_superuser(email=cls.admin_user_login_credentials.get("email"), first_name="admin", last_name="user", password=cls.admin_user_login_credentials.get('password'))

        # create user addresses
        cls.host_address = UserAddress.objects.create(email=cls.host, address_1='Tellplatz', address_1_house_nr=11, zip_code='4053', city='Basel', country='CH')
        cls.host_venue = DiningVenue.objects.create(dining_venue=cls.host_address)
        cls.dining_table = DiningTable.objects.create(dining_venue=cls.host_venue, total_seats=5)
        cls.guest_address = UserAddress.objects.create(email=cls.guest, address_1='Inselhofstrasse', address_1_house_nr=5, zip_code='8008', city='Zurich', country='CH')

        # create dishes and menus
        cls.menu = Menu.objects.create(name="Test Menu", creator=cls.host)
        cls.course_1 = Course.objects.create(name="Test Course 1", description="This is a Test Course 1", creator=cls.host)
        cls.course_2 = Course.objects.create(name="Test Course 2", description="This is a Test Course 2", creator=cls.host)
        courses = [cls.course_1, cls.course_2]
        cls.menu_item = []

        for course in courses:
            menu_item_data = {
                'course': course,
                'course_type': 20,
                'description': "Test Description",
                'course_position': courses.index(course),
                'price': 10.0,
                'tags': "Tag1, Tag2",
            }

            cls.menu_item.append(MenuItem.objects.create(menu=cls.menu, **menu_item_data))

        cls.dinner = Dinner.objects.create(name="Test Dinner setUp()", host=cls.host, dining_venue=cls.host_venue, status=1)

        cls.weekday_1 = 5
        cls.weekday_2 = 6
        cls.dinner_schedule_1 = DinnerSchedule.objects.create(dinner=cls.dinner, weekday=cls.weekday_1, from_hour=datetime.time(hour=19, minute=30), to_hour=datetime.time(hour=23, minute=30))
        cls.dinner_schedule_2 = DinnerSchedule.objects.create(dinner=cls.dinner, weekday=cls.weekday_2, from_hour=datetime.time(hour=17, minute=30), to_hour=datetime.time(hour=23, minute=30))

        # create reservations
        cls.date_past = datetime.date(year=2024, month=7, day=19)
        cls.date_future = datetime.date.today() + datetime.timedelta(days=(21 + (cls.weekday_1 - datetime.date.today().isoweekday())))

        cls.reservation_past_1 = Reservation.objects.create(dinner=cls.dinner, from_hour=DinnerSchedule.objects.get_schedule_by_dinner_and_weekday(dinner_id=cls.dinner.id, weekday=cls.date_past.isoweekday()).from_hour, to_hour=DinnerSchedule.objects.get_schedule_by_dinner_and_weekday(dinner_id=cls.dinner.id, weekday=cls.date_past.isoweekday()).to_hour, guest=cls.guest, message_guest="", net_price=15, nomad_fee=5, vat=1, amount_guests="3", date=cls.date_past, confirmation_status=1)
        cls.reservation_past_2 = Reservation.objects.create(dinner=cls.dinner, from_hour=DinnerSchedule.objects.get_schedule_by_dinner_and_weekday(dinner_id=cls.dinner.id, weekday=cls.date_past.isoweekday()).from_hour, to_hour=DinnerSchedule.objects.get_schedule_by_dinner_and_weekday(dinner_id=cls.dinner.id, weekday=cls.date_past.isoweekday()).to_hour, guest=cls.guest, message_guest="", net_price=15, nomad_fee=5, vat=1, amount_guests="2", date=cls.date_past, confirmation_status=1)
        cls.reservation_1 = Reservation.objects.create(dinner=cls.dinner, from_hour=DinnerSchedule.objects.get_schedule_by_dinner_and_weekday(dinner_id=cls.dinner.id, weekday=cls.date_past.isoweekday()).from_hour, to_hour=DinnerSchedule.objects.get_schedule_by_dinner_and_weekday(dinner_id=cls.dinner.id, weekday=cls.date_past.isoweekday()).to_hour, guest=cls.guest, message_guest="", net_price=15, nomad_fee=5, vat=1, amount_guests="1", date=cls.date_future)
        cls.reservation_2 = Reservation.objects.create(dinner=cls.dinner, from_hour=DinnerSchedule.objects.get_schedule_by_dinner_and_weekday(dinner_id=cls.dinner.id, weekday=cls.date_past.isoweekday()).from_hour, to_hour=DinnerSchedule.objects.get_schedule_by_dinner_and_weekday(dinner_id=cls.dinner.id, weekday=cls.date_past.isoweekday()).to_hour, guest=cls.guest, message_guest="", net_price=15, nomad_fee=5, vat=1, amount_guests="2", date=cls.date_future)
        cls.reservation_3 = Reservation.objects.create(dinner=cls.dinner, from_hour=DinnerSchedule.objects.get_schedule_by_dinner_and_weekday(dinner_id=cls.dinner.id, weekday=cls.date_past.isoweekday()).from_hour, to_hour=DinnerSchedule.objects.get_schedule_by_dinner_and_weekday(dinner_id=cls.dinner.id, weekday=cls.date_past.isoweekday()).to_hour, guest=cls.guest, message_guest="", net_price=15, nomad_fee=5, vat=1, amount_guests="3", date=cls.date_future)
        cls.reservation_4 = Reservation.objects.create(dinner=cls.dinner, from_hour=DinnerSchedule.objects.get_schedule_by_dinner_and_weekday(dinner_id=cls.dinner.id, weekday=cls.date_past.isoweekday()).from_hour, to_hour=DinnerSchedule.objects.get_schedule_by_dinner_and_weekday(dinner_id=cls.dinner.id, weekday=cls.date_past.isoweekday()).to_hour, guest=cls.guest, message_guest="", net_price=15, nomad_fee=5, vat=1, amount_guests="4", date=cls.date_future)
