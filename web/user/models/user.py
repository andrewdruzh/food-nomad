"""
Custom User Account Model
file: user/models/user.py

resources:
https://github.com/LeoneBacciu/django-email-verification --> email verification
"""

import logging

from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.contrib.contenttypes.models import ContentType
from rating_system.models import AverageRating

from uuid import uuid4

logger = logging.getLogger(__name__)


class CustomAccountManager(BaseUserManager):
    """
    Custom user model managers where email is the unique identifiers for authentication instead of usernames.
    """
    def create_user(self, email, first_name, last_name, password=None, **other_fields):
        if not last_name:
            raise ValueError(_('Users must have a last name'))
        elif not first_name:
            raise ValueError(_('Users must have a first name'))
        elif not email:
            raise ValueError(_('Users must provide an email address'))

        user = self.model(
            email=self.normalize_email(email),
            first_name=first_name,
            last_name=last_name,
            **other_fields
        )
        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(self, email, first_name, last_name, password=None, **other_fields):
        """
        Create and save a SuperUser with the given email and password.
        """

        other_fields.setdefault('staff', True)
        other_fields.setdefault('superuser', True)
        other_fields.setdefault('admin', True)

        user = self.create_user(
            email=self.normalize_email(email),
            first_name=first_name,
            last_name=last_name,
            password=password,
            **other_fields
        )

        if other_fields.get('staff') is not True:
            raise ValueError('Superuser must be assigned to staff=True.')
        if other_fields.get('superuser') is not True:
            raise ValueError('Superuser must be assigned to superuser=True.')

        user.save(using=self._db)

        return user


class User(AbstractBaseUser, PermissionsMixin):
    # basic information
    id = models.UUIDField(default=uuid4, editable=False, primary_key=True)
    email = models.EmailField(_('email address'), unique=True)
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    #username = models.CharField(max_length=150, null=True, blank=True, unique=False) # 'username' shall not be mandatory & might be removed completely from db.

    # Registration Date
    date_joined = models.DateTimeField(default=timezone.now)  ## todo: unterschied zu 'auto_now_add=True'

    # Permissions
    admin = models.BooleanField(default=False)
    superuser = models.BooleanField(default=False)
    staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    objects = CustomAccountManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ('first_name',
                       'last_name')  # Note: USERNAME_FIELD not to be included in this list!

    def __str__(self):
        return self.email

    @property
    def full_name(self):
        """
        Returns the person's full name.
        """
        return f"{self.first_name} {self.last_name}"

    def has_perm(self, perm, obj=None):
        """
        For checking permissions. to keep it simple all admin have ALL permissions
        """
        # Fast-path for admins/superusers
        if getattr(self, "is_admin", False) or getattr(self, "is_superuser", False):
            return True
        # Delegate to Django's built-in permission machinery
        return super().has_perm(perm, obj)

    def has_module_perms(self, app_label):
        """
        Give admins/superusers everything; otherwise default behavior
        """
        if getattr(self, "is_admin", False) or getattr(self, "is_superuser", False):
            return True
        return super().has_module_perms(app_label)

    @property
    def is_staff(self):
        """
        Is the user a member of staff?
        """
        # Simplest possible answer: All admins are staff
        return self.staff

    @property
    def is_superuser(self):
        """
        Is the user a member of staff?
        """
        # Simplest possible answer: All admins are staff
        return self.superuser

    @property
    def is_admin(self):
        """
        Is the user a member of staff?

        Simplest possible answer: All admins are staff
        """

        return self.admin

    @property
    def get_average_rating(self):

        avg_ratings = AverageRating.objects.filter(
            content_type=ContentType.objects.get_for_model(self),
            object_id=self.pk
        )

        logger.debug(f"Menu.get_average_rating: {avg_ratings}")

        return avg_ratings
