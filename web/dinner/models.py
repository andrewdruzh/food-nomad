import json
import logging
from datetime import date, datetime, timedelta
from django.apps import apps
from django.db import models, IntegrityError
from django.conf import settings
from django.contrib.contenttypes.fields import GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _
from django.urls import reverse
from main.src.mixins.image_editing import ImageEditing, PathAndRename
from meta.models import ModelMeta
from zoneinfo import ZoneInfo

# import models
from dining_table.models import DiningVenue
from main import choices
from main.models import UUIDBaseModel
from menus.models import Menu
from rating_system.models import Review, AverageRating

# import managers
from dinner.managers.dinner import DinnerManager
from dining_table.managers.dining_menu import DiningMenuManager
from dinner.managers.dinner_schedule import DinnerScheduleManager

logger = logging.getLogger(__name__)
DINNER_IMG_UPLOAD_PATH = 'img/dinner_picture/'


class Dinner(ModelMeta, UUIDBaseModel):
    class PreparationTime(models.IntegerChoices):
        NONE = 0, _('no preperation time')
        HALF_DAY = 6, _('6 hours')
        RESERVED = 12, _('12 hours')
        ONE_DAY = 24, _('1 day')
        TWO_DAYS = 48, _('2 days')
        THREE_DAYS = 72, _('3 days')

    """
    Dinner == event
    Foreign Keys: 'DinnerSchedule'

    resources:
    https://stackoverflow.com/questions/68776480/django-store-actual-availability-and-query-the-available-schedule-for-new-bookin
    """
    host = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name=_('host'))
    name = models.CharField(max_length=100, verbose_name=_('event name'), help_text=_('give your event a catchy name'),
                            default="", null=True, blank=True)
    slug = models.SlugField(max_length=255, unique=False, blank=True, null=True, default="")

    dining_venue = models.ForeignKey(DiningVenue, on_delete=models.SET_NULL, null=True, related_name='diningvenue')
    dining_menu = models.ManyToManyField(Menu, through='DiningMenu', blank=True)

    status = models.PositiveSmallIntegerField(default=choices.Status.OFFLINE, verbose_name=_("event status"),
                                              help_text=_("Online = publish"),
                                              choices=choices.Status.choices)
    complete = models.BooleanField(default=False, null=False, blank=True)
    reviews = GenericRelation(Review)
    average_rating = GenericRelation(AverageRating)
    description = models.TextField(max_length=500,
                                   verbose_name=_('event description'),
                                   help_text=_('provide a meaningful event description!'),
                                   default="",
                                   null=False,
                                   blank=True)
    language = models.CharField(max_length=2, choices=settings.LANGUAGES, default='en')
    prep_time = models.PositiveSmallIntegerField(default=PreparationTime.NONE, choices=PreparationTime.choices,
                                                 verbose_name=_('preperation time'),
                                                 help_text=_('set the time you need to prepare'))

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    _metadata = {
        'title': 'name',
        'author': 'host',
        'image': 'get_header_image_url',
        'updated_at': 'updated_at',
        'description': 'description',
        'keywords': 'all_tags',
        'json_ld': 'get_structured_data',
    }

    __translatable_fields__ = ['name', 'slug', 'description']

    objects = DinnerManager()

    def __str__(self):
        return f'{self.dining_venue}_{self.name}'

    def get_structured_data(self):
        """
        returns a JSON-LD object for SEO
        """
        # Get all schedules related to this dinner
        schedules = self.schedule.all()

        # Map weekdays from integer to their string representation
        day_of_week_map = dict(DinnerSchedule.DAYS_OF_WEEK)

        # Generate the 'byDay' list dynamically based on schedules
        by_day = []
        for schedule in schedules:
            day_data = {
                "@type": "DayOfWeek",
                "name": day_of_week_map[schedule.weekday].capitalize(),
                "startTime": schedule.from_hour.strftime("%H:%M"),
            }
            by_day.append(day_data)

        start_date = datetime.now(ZoneInfo("UTC"))
        formatted_start_date = str(start_date.strftime("%Y-%m-%d"))

        # Calculate the end date, 3 months (approximately 90 days) from the start date
        end_date = start_date + timedelta(days=90)
        formatted_end_date = str(end_date.strftime("%Y-%m-%d"))

        # get dinner images
        all_images, dinner_images, menu_images, course_images = Dinner.objects.filter_all_pictures_of_dinner(dinner_id=self.id)

        sd = {
            "@context": "https://schema.org",
            "@type": "Event",
            "name": self.name,
            "startDate": formatted_start_date,
            "endDate": formatted_end_date,
            "eventSchedule": [
                {
                    "@type": "Schedule",
                    "repeatFrequency": "P1W",  # todo: get frequency from schedule
                    "byDay": by_day,
                }
            ],
            "location": {
                "@type": "Place",
                "name": f"{self.host.first_name}'s dining venue",
                "address": {
                    "@type": "PostalAddress",
                    "addressLocality": str(self.dining_venue.dining_venue.city),
                    "addressRegion": str(self.dining_venue.dining_venue.country),
                    "postalCode": str(self.dining_venue.dining_venue.zip_code),
                    "addressCountry": str(self.dining_venue.dining_venue.country),
                }
            },
            "description": self.description,
            "image": [img.pic_1x1.url for img in all_images],
            "organizer": {
                "@type": "Person",
                "name": self.host.first_name,
                "image": self.host.userprofile.pic_1x1.url,
                "url": reverse("user-profile-detail", args=[self.host.id]),
            }
        }

        return json.dumps(sd)

    @property
    def is_complete(self):
        return self.complete

    def get_header_image_url(self):
        # Ensure this method returns the correct URL format
        logger.debug(f"'get_header_image_url function -> {self.header_image_resized.url}")
        img = self.dinnerpicture_set.first()

        return img.pic_1x1.url if img.pic_1x1 else None

    @property
    def all_images(self):
        all_images, dinner_images, menu_images, course_images = Dinner.objects.filter_all_pictures_of_dinner(
            dinner_id=self.id)

        return all_images

    @property
    def all_tags(self):
        return Dinner.objects.filter_all_tags(dinner=self)

    @property
    def confirmed_events(self):
        return Dinner.objects.filter_confirmed_reservations_by_dinner(self)

    @property
    def blocked_and_next_date(self):
        """
        Calculate and return the blocked dates based on the preparation time.
        returns: The date to be selected.
        """
        Reservation = apps.get_model('reservation',
                                     'Reservation')  # import Reservation model with get_model function to avoid circular imports.

        # Get blocked days from the Dinner model
        lst_blocked_days = Dinner.objects.filter_not_available_dinner_days(dinner_id=self.id)

        # Get blocked days from the Reservation model
        reservation_blocked_days = [
            [blocked_date.year, blocked_date.month, blocked_date.day]
            for blocked_date in Reservation.objects.filter_unavailable_events_by_host_and_dinner(
                host=self.host,
                confirmation_status=[0, 2],
                dinner=self.id
            )
        ]

        lst_blocked_days += reservation_blocked_days

        # Calculate available event days of the week
        week = list(range(1, 8))
        event_days = [day for day in week if day not in [blocked_day for blocked_day in lst_blocked_days]]

        today = date.today()
        now = datetime.now()
        blocked_period = now + timedelta(hours=self.prep_time)

        # Block dates within the preparation period
        for day in event_days:
            schedule = self.schedule.filter(weekday=day).first()
            if schedule:
                event_date = today + timedelta(days=(day - today.isoweekday() + 7) % 7)
                event_time = datetime.combine(event_date, schedule.from_hour)

                if now < event_time < blocked_period:
                    lst_blocked_days.append([event_date.year, event_date.month, event_date.day])

        # Calculate the next available date
        next_available_isoweekday = None
        for d in sorted(event_days):
            schedule = self.schedule.filter(weekday=d).first()
            if schedule:
                potential_date = today + timedelta(days=(d - today.isoweekday() + 7) % 7)
                if d >= blocked_period.isoweekday() and schedule.from_hour > blocked_period.time():
                    next_available_isoweekday = d
                    break
                elif potential_date > blocked_period.date():
                    # todo: is this logic correct?
                    next_available_isoweekday = d
                    break

        if next_available_isoweekday is not None:
            # if next event is within 7 days
            days_until_next_date = (next_available_isoweekday - today.isoweekday() + 7) % 7
            date_select = today + timedelta(days=days_until_next_date)
        else:
            # if next event is after 7 days
            days_until_next_date = (min(event_days) - today.isoweekday() + 7) % 7
            date_select = today + timedelta(days=days_until_next_date)

        return {
            "blocked_dates": lst_blocked_days,
            "date_select": date_select
        }

    def get_absolute_url(self):
        return reverse("dinner-detail", args=[self.slug, str(self.id)])

    @property
    def get_average_rating(self):

        avg_ratings = AverageRating.objects.filter(
            content_type=ContentType.objects.get_for_model(self),
            object_id=self.pk
        )

        logger.debug(f"Menu.get_average_rating: {avg_ratings}")

        return avg_ratings

    def save(self, *args, **kwargs):
        # Ensure at least one translated name exists
        if not any(getattr(self, f"name_{lang_code[:2]}", None) for lang_code, _ in settings.LANGUAGES):
            raise ValueError("At least one translated name field must be set.")

        # Generate slugs for each language if name is present
        for lang_code, _ in settings.LANGUAGES:
            name_field = f"name_{lang_code[:2]}"
            slug_field = f"slug_{lang_code[:2]}"
            name_val = getattr(self, name_field, None)
            if name_val:
                slug_val = slugify(name_val)
                if getattr(self, slug_field, "") != slug_val:
                    setattr(self, slug_field, slug_val)
        try:
            return super().save(*args, **kwargs)
        except IntegrityError as exc:
            raise ValueError(
                {
                    'name': [
                        "This name or slug is already in use. Please choose a different one.",
                        f"(field: {slug_field}, value: {getattr(self, slug_field, None)}, lang: {lang_code})"
                    ],
                    'exception': str(exc),
                }
            )


class DinnerPicture(ImageEditing, UUIDBaseModel):
    dinner = models.ForeignKey(Dinner, on_delete=models.CASCADE)
    header_image = models.BooleanField(default=False)

    # Profile Pictures
    pic_orig = models.ImageField(upload_to=PathAndRename(DINNER_IMG_UPLOAD_PATH, 'orig'),
                                 default='img/dinner/default.jpg',
                                 verbose_name=_('dinner picture original'))

    pic_resized = models.ImageField(upload_to=PathAndRename(DINNER_IMG_UPLOAD_PATH, 'resized'),
                                    default='img/dinner/default.jpg',
                                    verbose_name=_('dinner picture resized'),
                                    null=True)

    __pic_orig = None

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['header_image', 'dinner'],
                name='unique_dinner_header_picture'),
        ]

        # only one header picture allowed
        verbose_name = _('dinner picture')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__pic_orig = self.pic_orig

    def __str__(self):
        return self.course


class DiningMenu(UUIDBaseModel):
    """
    M2M Model to combine menus and dinners
    """

    dinner = models.ForeignKey(Dinner, on_delete=models.CASCADE, related_name='diningmenu')
    menu = models.ForeignKey(Menu, on_delete=models.CASCADE, related_name='menu')
    price = models.PositiveSmallIntegerField(verbose_name=_('dinner price'), blank=True, null=True)

    objects = DiningMenuManager()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['dinner', 'menu'],
                name='unique_dinner_menu_pair',
            ),
        ]

        verbose_name = _('dining menu')

    def __str__(self):
        return f"{self.dinner.name}_{self.menu.name}"


class DinnerSchedule(UUIDBaseModel):
    """
    Availability resp. schedules of dinners/events
    """

    DAYS_OF_WEEK = (
        (1, _('monday')),
        (2, _('tuesday')),
        (3, _('wednesday')),
        (4, _('thursday')),
        (5, _('friday')),
        (6, _('saturday')),
        (7, _('sunday')),
    )

    dinner = models.ForeignKey(Dinner, on_delete=models.CASCADE, related_name='schedule')

    # schedules
    weekday = models.IntegerField(choices=DAYS_OF_WEEK, null=True)
    from_hour = models.TimeField()
    to_hour = models.TimeField(null=True, blank=True)
    remark = models.CharField(max_length=250, verbose_name=_('remarks'),
                              help_text=_('name specific information for this date'), blank=True, null=True)

    objects = DinnerScheduleManager()

    class Meta:
        verbose_name = _('dinner schedule')

    def __str__(self):
        return f"{self.dinner.name} {self.weekday}"


class DinnerOneOff(UUIDBaseModel):
    """
    One off or single events for dinner
    """
    dinner = models.ForeignKey(Dinner, null=True, on_delete=models.CASCADE)
    start = models.DateTimeField(verbose_name=_('dinner beginning'),
                                 help_text=_('at which time do you wish to host your guests'))
    duration = models.PositiveSmallIntegerField(verbose_name=_('dinner duration'),
                                                help_text=_('how long do you intend to host your guests'))
