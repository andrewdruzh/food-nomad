"""
file: user_profile/models/user_profile.py

source:
https://stackoverflow.com/questions/62739178/django-save-multiple-versions-of-an-image
https://stackoverflow.com/questions/4269605/django-override-save-for-model
https://stackoverflow.com/questions/24373341/django-image-resizing-and-convert-before-upload
https://stackoverflow.com/questions/1355150/when-saving-how-can-you-check-if-a-field-has-changed
"""

# User profile model to extend the custom user model
from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.translation import gettext_lazy as _
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django_countries.fields import CountryField

from main.models import UUIDBaseModel
from main.src.mixins.image_editing import ImageEditing, PathAndRename

from user_profile.models.validators import validate_minimum_age
from django.core.validators import MinLengthValidator, MaxLengthValidator

# Import Pic Formats
PIC_FORMATS = settings.PIC_FORMATS
IMG_UPLOAD_PATH = 'img/profile_picture/'


class GenderList(models.TextChoices):
    MALE = 'm', _('male')
    FEMALE = 'f', _('female')
    DIVERSE = 'd', _('diverse')


class UserProfile(ImageEditing, UUIDBaseModel):
    email = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    email_verified_at = models.DateTimeField(null=True, default=None, blank=True)

    gender = models.CharField(max_length=1, default='', choices=GenderList.choices, blank=True,
                              verbose_name=_('Gender'))

    languages = CountryField(multiple=True, verbose_name=_('Spoken languages'), help_text=_('Which languages do you speak?'), blank=True)

    birthdate = models.DateField(verbose_name=_('Birthdate'),
                                 help_text=_('Enter your birthdate'),
                                 blank=True,
                                 null=True,
                                 validators=[validate_minimum_age])

    # Contact Information
    phone_number = models.CharField(max_length=20,
                                    default='',
                                    verbose_name=_('Telephone number'),
                                    blank=True)
    phone_verified_at = models.DateTimeField(null=True, blank=True)

    # Other User Information
    host = models.BooleanField(default=False, blank=True)
    user_updated_at = models.DateTimeField(auto_now=True)
    description = models.TextField(max_length=500,
                                   validators=[
                                       MaxLengthValidator(limit_value=500, message=_('Keep the information compact and less than 500 characters.')),
                                   ],
                                   blank=True,
                                   default='',
                                   verbose_name=_('Tell us about yourself'),
                                   help_text=_('Provide information'))

    language = models.CharField(blank=True, max_length=2, choices=settings.LANGUAGES, default='en')

    # Profile Pictures
    pic_orig = models.ImageField(upload_to=PathAndRename(IMG_UPLOAD_PATH, 'orig'),
                                 default='img/profile_picture/default.jpg',
                                 verbose_name=_('profile picture original'),
                                 )

    pic_resized = models.ImageField(upload_to=PathAndRename(IMG_UPLOAD_PATH, 'resized'),
                                    default='img/profile_picture/default.jpg',
                                    verbose_name=_('profile picture resized'),
                                    )

    __translatable_fields__ = ['description']

    __pic_orig = None

    class Meta:
        verbose_name = _('user profile')

    def __init__(self, *args, **kwargs):
        super(UserProfile, self).__init__(*args, **kwargs)
        self.__pic_orig = self.pic_orig

    def __str__(self):
        return f"{self.email}"

from django.contrib.auth import get_user_model

User = get_user_model()


@receiver(post_save, sender=User)
def create_profile(sender, **kwargs):

    user = kwargs["instance"]
    created = kwargs["created"]

    if created:
        user_profile = UserProfile(email=user)
        user_profile.save()
        post_save.connect(create_profile, sender=User)

        # send e-mail notification upon registration
        email_subject = "Yay... Someone joined food nomad"
        email_message = render_to_string('user/email/admin_registration_notification.html', {'user': user})
        host_email_message_plain = strip_tags(email_message)  # Strip HTML tags for plain text version
        send_mail(
            email_subject,
            host_email_message_plain,
            f'{settings.DEFAULT_FROM_EMAIL}',  # Replace with your email
            [f'{settings.DEFAULT_FROM_EMAIL}', 'a.nagy@gmx.ch'],
            html_message=email_message
        )
