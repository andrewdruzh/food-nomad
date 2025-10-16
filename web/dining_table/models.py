"""
file: dining_table/models.py
Database tables for dining tables
"""
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _

# import models
from main.models import UUIDBaseModel
from user_profile.models import UserAddress

# import custom functions
from main.src.mixins.image_editing import ImageEditing, PathAndRename

# import managers
from dining_table.managers.seat import SeatManager
from dining_table.managers.dining_venue import DiningVenueManager

from dining_table.managers.dining_table import DiningTableManager

# Import static variables
PIC_FORMATS = settings.PIC_FORMATS
VENUE_IMAGE_UPLOAD_PATH = 'img/dining_venue/'


# todo: this class is dublicate
class ReservationStatus(models.IntegerChoices):
    ACTIVE = 0, _('active')
    CANCELLED_BY_HOST = 1, _('cancelled by host')
    CANCELLED_BY_GUEST = 2, _('cancelled by guest')
    SUSPENDED = 3, _('suspended')
    BLOCKED = 4, _('blocked')


class Status(models.IntegerChoices):
    ACTIVE = 0, _('active')
    SUSPENDED = 1, _('suspended')
    BLOCKED = 2, _('blocked')


class DiningVenue(UUIDBaseModel):
    """
    Database for the dining venues (addresses resp. location). --> Cinema
    todo: wieso brauche ich diese Tabelle? reicht ein flag bei UserAddress?
    """
    dining_venue = models.OneToOneField(UserAddress,
                                        null=True,
                                        blank=True,
                                        on_delete=models.SET_NULL,
                                        verbose_name=_('location'),
                                        help_text=_('select the address for your event'))

    description = models.TextField(max_length=500, verbose_name=_('dining venue description'), blank=True, null=True)
    status = models.CharField(max_length=1, choices=Status.choices, default='0')  # todo: is this useful?

    objects = DiningVenueManager()

    def __str__(self):
        try:
            return f"{self.dining_venue.email} {self.dining_venue.full_address}"
        except AttributeError:
            return f"{self.dining_venue}"


class DiningTable(UUIDBaseModel):
    """
    Database for hosting multiple tables in a venue (Template --> "Auditorium")
    """
    dining_venue = models.ForeignKey(DiningVenue, null=True, on_delete=models.CASCADE, related_name='dining_table')
    description = models.TextField(max_length=500, blank=True, null=True, verbose_name=_("dining table description"))
    total_seats = models.PositiveSmallIntegerField(null=False, blank=False, default=1)
    status = models.PositiveSmallIntegerField(choices=Status.choices, default=0)

    objects = DiningTableManager()

    def __str__(self):
        return f'{self.status}_{self.dining_venue}_{self.total_seats}'


class DiningVenuePicture(ImageEditing, UUIDBaseModel):
    """
    pictures of venue.
    """
    dining_venue = models.ForeignKey(DiningVenue, on_delete=models.CASCADE)
    alt_text = models.CharField(max_length=255, blank=True, default="")
    pic_orig = models.ImageField(upload_to=PathAndRename(VENUE_IMAGE_UPLOAD_PATH, 'orig'),
                                 default='img/profile_picture/default_orig.jpg',
                                 verbose_name=_('venue picture'),
                                 help_text=_('upload pictures of the venue'),
                                 null=False)

    pic_640 = models.ImageField(upload_to=PathAndRename(VENUE_IMAGE_UPLOAD_PATH, '640'),
                                default='img/profile_picture/default_200.jpg',
                                null=True)

    __pic_orig = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__pic_orig = self.pic_orig

    def __str__(self):
        return f"{self.pic_orig}"

    def save(self, *args, **kwargs):
        """
        If the instance already has been saved, it has an id and we set force_update to True
        """
        if self.id:
            force_update = True
        else:
            force_update = False

        if self.pic_orig != self.__pic_orig:
            # Original image has changed - create thumbnail
            if not self.make_thumbnail(formats=PIC_FORMATS, orig_pic_fieldname='pic_orig'):
                # set to a default thumbnail
                raise Exception('Could not create thumbnail - is the file type valid?')

        # Force an UPDATE SQL query if we're editing the image to avoid integrity exception
        super(DiningVenuePicture, self).save(force_update=force_update, *args, **kwargs)
        self.__pic_orig = self.pic_orig


class Seat(UUIDBaseModel):
    dining_table = models.ForeignKey(DiningTable, on_delete=models.CASCADE, related_name='seat')
    nr = models.PositiveSmallIntegerField()

    objects = SeatManager()

    class Meta:
        ordering = ['dining_table', 'nr']

        constraints = [
            models.UniqueConstraint(
                fields=['dining_table', 'nr'],
                name='unique_seat_per_table'
            ),
        ]


    def __str__(self):
        return f'Seat {self.nr}'
