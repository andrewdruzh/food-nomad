"""
file: user_profile/managers/user_addresses.py
User profile model to extend the custom user model
"""

from django.db import models
from django.db.models import Q
from django_countries.fields import CountryField
from django.contrib.gis.db import models as geomodel
from django.utils.translation import gettext_lazy as _
from uuid import uuid4

# Import custom user model
from django.conf import settings

from main.models import UUIDBaseModel
from user_profile.managers.user_addresses import UserAddressManager
from user_profile.models.validators import validate_unique_home_address


class UserAddress(UUIDBaseModel):
    class AddressType(models.TextChoices):
        HOME = 'h', _('home address')
        DINING_TABLE = 'd', _('dining table')
        INVOICE = 'i', _('invoice address')

    email = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    # Address Types
    home_address = models.BooleanField(default=None, null=True, blank=True, help_text=_('set your home address'), verbose_name=_('home address'))
    billing_address = models.BooleanField(default=None, null=True, blank=True, help_text=_('set your billing address'), verbose_name=_('billing address'))
    is_dining_venue = models.BooleanField(default=True, help_text=_('set your dining address'), verbose_name=_('dining address'))

    address_type = models.CharField(max_length=1, choices=AddressType.choices, blank=True, default='', help_text=_('choose the type of the address'), verbose_name=_('address type'))
    address_1 = models.CharField(max_length=100, blank=True, default='', verbose_name=_('address'), help_text=_('enter the address'))
    address_1_house_nr = models.CharField(max_length=10, blank=True, default='', help_text=_('enter the house number'), verbose_name=_('nr.'))
    address_2 = models.CharField(max_length=100, blank=True, default='', help_text=_('enter floor, apartment no., etc.'), verbose_name=_('address suffix')) # todo: consider removing null=true
    zip_code = models.CharField(max_length=6, blank=True, default='', help_text=_('enter a valid postal code'), verbose_name=_('post code'))
    city = models.CharField(max_length=100, blank=True, default='', verbose_name=_('city'))
    country = CountryField(blank_label=_("select country"), help_text=_("select country"), verbose_name=_('country'), blank=True, default='')

    objects = UserAddressManager()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['email', 'address_1', 'address_1_house_nr', 'address_2', 'zip_code', 'city', 'country'],
                                    name='unique_address_per_user'),
            models.UniqueConstraint(
                fields=['email'],
                condition=Q(home_address=True),
                name='unique_home_address_per_user'
            ),
            models.UniqueConstraint(
                fields=['email'],
                condition=Q(billing_address=True),
                name='unique_billing_address_per_user'
            ),

        ]

        models.UniqueConstraint(fields=['header_image', 'dinner'], name='unique_dinner_header_picture')
        verbose_name = _('user address')

    def __str__(self):
        return f"{self.email}_{self.address_type}"

    @property
    def full_address(self):
        return ', '.join(filter(None, (f"{self.address_1} {self.address_1_house_nr}", self.address_2, f"{self.zip_code} {self.city}", self.country.name)))


class GeoLocation(geomodel.Model):
    id = models.UUIDField(default=uuid4, editable=False, primary_key=True)
    user_address = geomodel.OneToOneField(UserAddress, on_delete=models.CASCADE)
    geom = geomodel.PointField(null=True, blank=True)

    def __str__(self):
        return f"{self.user_address.email.email} {self.user_address.address_1}"
