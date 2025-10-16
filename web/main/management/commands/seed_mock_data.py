import datetime
import logging

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.contrib.gis.geos import Point
from django.contrib.sites.models import Site
from django.db import IntegrityError
from django.utils import translation
from django.conf import settings

from courses.models import Course
from dining_table.models import DiningTable
from dinner.models import Dinner, DinnerSchedule, DiningVenue
from main import choices
from main.src import geocoding
from menus.models import Menu, MenuItem
from reservation.models import Reservation
from user_profile.models.user_addresses import UserAddress, GeoLocation
from user_profile.models.user_profile import UserProfile

logger = logging.getLogger(__name__)
User = get_user_model()


class Command(BaseCommand):
    help = 'Seed mock data for development'

    def handle(self, *args, **kwargs):
        sites = Site.objects.get_or_create(id=settings.SITE_ID,defaults={
                "domain": "localhost:8000",
                "name": "localhost:8000"
            }
        )

        # User credentials
        host_login_credentials = {'email': 'test-host@testuser.com', 'password': '12345'}
        guest_login_credentials = {'email': 'test-guest@testuser.com', 'password': '12345'}
        admin_user_login_credentials = {'email': 'michael@testuser.com', 'password': '12345'}

        # Course, Menu, Dinner Data
        with translation.override('en'):
            course_1_description = (
                "Begin your meal with a vibrant starter crafted from the freshest seasonal vegetables and fragrant "
                "herbs, lightly dressed with a citrus vinaigrette. Our kitchen team prepares this course to awaken "
                "your senses and set the tone for the evening. Served family-style, it invites conversation and a "
                "sense of togetherness at the table. This dish balances bright, zesty flavors and earthy notes, "
                "offering a memorable introduction."
            )

            course_2_description = (
                "The main course is a modern twist on classic comfort food, artfully plated to delight both the "
                "eye and palate. Guests choose between a perfectly roasted chicken breast, a tender fillet of fish, "
                "or a rich vegetarian option, all served with seasonal root vegetables and a silky reduction sauce. "
                "Each bite blends nostalgic warmth with creative spice notes. Garnished with microgreens and sea salt, "
                "this dish will be a highlight."
            )

            menu_description = (
                "Our menu is a curated journey through classic and contemporary European flavors, beginning with "
                "refreshing appetizers and ending in a decadent dessert. Each dish is thoughtfully developed using "
                "local produce, sustainable proteins, and house-made sauces. Expect a progression of flavors: bright "
                "citrus and herbs in starters, deep complexity in mains, and playful sweetness in desserts. "

            )

            dinner_description = (
                "Experience an intimate dinner focused on connection and discovery in a welcoming, cozy atmosphere. "
                "Our event gathers select guests for a multi-course meal, served family-style to inspire sharing "
                "and conversation. From a welcome drink to the final dessert, every detail is planned: attentive "
                "service, warm lighting, and a relaxing soundtrack. Whether for a special occasion or a casual night "
                "out."
            )

            host_description = (
                "As your host, I bring passion for food and hospitality to every event, creating unique experiences "
                "for each guest. Sharing a meal is more than just eating—it’s about connecting, exchanging stories, "
                "and building memories. Whether you’re a foodie or simply seeking a relaxed evening, I ensure every "
                "detail is considered, from fresh local ingredients to curated ambiance. My goal is to make you feel "
                "at home."
            )

        # Create users
        host, _ = User.objects.get_or_create(email=host_login_credentials['email'], defaults={
            'first_name': 'host',
            'last_name': 'nomad',
            'superuser': True,
            'staff': True,
            'admin': True,
        })
        host.set_password(host_login_credentials['password'])
        host.save()

        profile, _ = UserProfile.objects.get_or_create(email=host)
        profile.description = host_description
        profile.save()

        guest, _ = User.objects.get_or_create(email=guest_login_credentials['email'], defaults={
            'first_name': 'guest',
            'last_name': 'nomad',
            'superuser': True,
            'staff': True,
            'admin': True,
        })
        guest.set_password(guest_login_credentials['password'])
        guest.save()

        admin_user, _ = User.objects.get_or_create(email=admin_user_login_credentials['email'], defaults={
            'first_name': 'admin',
            'last_name': 'user',
            'superuser': True,
            'staff': True,
            'admin': True,
        })

        admin_user.set_password(admin_user_login_credentials['password'])
        admin_user.save()

        # Create addresses and venue
        host_address, _ = UserAddress.objects.update_or_create(email=host, defaults={
            "address_1": 'Tellplatz', "address_1_house_nr": 11, "zip_code": '4053', "city": 'Basel', "country": 'CH'})
        try:
            # geocoding and saving coordinates to database
            location = geocoding.addr_2_location(host_address.full_address)
            GeoLocation.objects.update_or_create(user_address=host_address,
                                                 defaults={'geom': Point(location.longitude, location.latitude)}
                                                 )
        except Exception as err:
            logger.error(f"Geolocating failed: {err}")

        host_venue, venue_created = DiningVenue.objects.get_or_create(dining_venue=host_address)
        dining_table, table_created = DiningTable.objects.get_or_create(dining_venue=host_venue, total_seats=5)

        logger.debug(f"dining_table created: {table_created}")
        logger.debug(f"venue created: {venue_created}")

        # Menu and courses
        with translation.override('en'):
            menu, menu_created = Menu.objects.update_or_create(name="Test Menu 1", defaults={
                "description": menu_description, "creator": host})
            course_1, course_1_created = Course.objects.update_or_create(name="My Twist on Caprese Salad", defaults={"description": course_1_description, "creator": host})
            course_2, course_2_created = Course.objects.update_or_create(name="Spaghetti alla Naggini", defaults={"description": course_2_description, "creator": host})
            logger.debug(f"Menu created: {menu_created}")
            logger.debug(f"Course 1 created: {course_1_created}")
            logger.debug(f"Course 2 created: {course_2_created}")

        menu.refresh_from_db()

        if not Menu.objects.filter(pk=menu.pk).exists():
            logger.error(f"Menu not created: {Menu.objects.filter(pk=menu.pk).exists()}")

        courses = [course_1, course_2]

        for index, course in enumerate(courses):
            defaults = {
                "course_type": 20,
                "course_position": index,
                "price": 10.0,
                "description": course.description,
            }
            try:
                menu_item, menu_item_created = MenuItem.objects.get_or_create(
                    menu=menu,
                    course=course,
                    defaults=defaults,
                )
                menu_item.tags.set(["Tag1", "Tag2"])
            except IntegrityError as err:
                logger.error(f"IntegrityError creating menu item: {err}"
                             f"{type(menu)}, {type(course)}")
                continue
            except ValueError as err:
                logger.error(f"ValueError creating menu item: {err}"
                             f"{type(menu)}, {type(course)}")

        with translation.override('en'):
            dinner, dinner_created = Dinner.objects.update_or_create(
                name="Test Dinner", host=host, defaults={
                    "dining_venue": host_venue, "status": choices.Status.ONLINE, "description": dinner_description
                }
            )

        try:
            dinner.dining_menu.set([menu])
            dinner.save()
        except IntegrityError as err:
            logger.error(f"IntegrityError creating dinner: {err}, {menu}, {type(menu)}")

        weekday_1 = 5  # Friday
        weekday_2 = 6  # Saturday

        dinner_schedule_1, schedule_1_created = DinnerSchedule.objects.get_or_create(
            dinner=dinner,
            weekday=weekday_1,
            from_hour=datetime.time(hour=19, minute=30),
            to_hour=datetime.time(hour=23, minute=30)
        )

        dinner_schedule_2, schedule_2_created = DinnerSchedule.objects.get_or_create(
            dinner=dinner,
            weekday=weekday_2,
            from_hour=datetime.time(hour=17, minute=30),
            to_hour=datetime.time(hour=23, minute=30)
        )

        date_past = datetime.date(year=2024, month=7, day=19)
        date_future_1 = datetime.date.today() + datetime.timedelta(days=(7 + (weekday_1 - datetime.date.today().isoweekday())))
        date_future_2 = datetime.date.today() + datetime.timedelta(days=(14 + (weekday_1 - datetime.date.today().isoweekday())))
        date_future_3 = datetime.date.today() + datetime.timedelta(days=(21 + (weekday_1 - datetime.date.today().isoweekday())))

        schedule = DinnerSchedule.objects.filter(dinner=dinner, weekday=weekday_1).first()

        Reservation.objects.get_or_create(
            dinner=dinner,
            from_hour=schedule.from_hour,
            to_hour=schedule.to_hour,
            guest=guest,
            message_guest="Hi, I’m interested in joining your dinner! Could you share more details? Thanks!",
            net_price=15,
            nomad_fee=5,
            vat=1,
            amount_guests=2,
            date=date_future_1,
            confirmation_status=1
        )

        Reservation.objects.get_or_create(
            dinner=dinner,
            from_hour=schedule.from_hour,
            to_hour=schedule.to_hour,
            guest=guest,
            message_guest="Hi, I’m interested in joining your dinner! Could you share more details? Thanks!",
            net_price=15,
            nomad_fee=5,
            vat=1,
            amount_guests=2,
            date=date_future_1,
            confirmation_status=2
        )

        Reservation.objects.get_or_create(
            dinner=dinner,
            from_hour=schedule.from_hour,
            to_hour=schedule.to_hour,
            guest=guest,
            message_guest="Hi, I’m interested in joining your dinner! Could you share more details? Thanks!",
            net_price=15,
            nomad_fee=5,
            vat=1,
            amount_guests=1,
            date=date_future_2,
            confirmation_status=0,
        )

        Reservation.objects.get_or_create(
            dinner=dinner,
            from_hour=schedule.from_hour,
            to_hour=schedule.to_hour,
            guest=guest,
            message_guest="Hi, I’m interested in joining your dinner! Could you share more details? Thanks!",
            net_price=15,
            nomad_fee=5,
            vat=1,
            amount_guests=2,
            date=date_past,
            confirmation_status=1,
        )

        self.stdout.write(self.style.SUCCESS('✔️ Mock data seeded successfully.'))
