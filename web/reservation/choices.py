from django.utils.translation import gettext_lazy as _
from django.db import models


class ConfirmationStatus(models.IntegerChoices):
    PENDING = 0, _('pending')
    CONFIRMED = 1, _('confirmed')
    DECLINED = 2, _('declined')
