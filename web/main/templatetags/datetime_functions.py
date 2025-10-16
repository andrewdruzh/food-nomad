from django import template
from django.utils import timezone
from django.utils.timesince import timesince
from django.utils.translation import gettext_lazy as _
import datetime
import logging

register = template.Library()
logger = logging.getLogger(__name__)


@register.filter
def time_display(timestamp):
    # Calculate the time difference
    diff_in_seconds = (timezone.now() - timestamp).total_seconds()

    # If the difference is less than 1 hour (3600 seconds), use timesince
    if diff_in_seconds < 3600:
        # less than an hour
        return f"{timesince(timestamp)} ago"
    elif diff_in_seconds < 86400:
        # less than a day
        return timestamp.strftime("%H:%M")
    elif diff_in_seconds < 172800:
        # less than two days
        return _("Yesterday")
    elif diff_in_seconds < 259200:
        # less than three days
        return timestamp.strftime("%A")
    else:
        return timestamp.strftime("%d.%m.%Y")


@register.filter
def datetime_display(timestamp):
    if isinstance(timestamp, str) and timestamp != "":
        timestamp = datetime.datetime.fromisoformat(timestamp)
    elif timestamp == "":
        return ""
    else:
        logger.error(f"cannot convert timestamp to datetime: {timestamp}")

    # Calculate the time difference
    diff_in_seconds = (timezone.now() - timestamp).total_seconds()

    # If the difference is less than 1 hour (3600 seconds), use timesince
    if diff_in_seconds < 3600:
        return f"{timesince(timestamp)} ago"

    # Otherwise, return the exact time (formatted as H:i)
    return timestamp.strftime("%d %m %Y at %H:%M")


@register.filter
def format_time_delta(target_date):
    """
    Returns hours, days or weeks remaining until a given date (i.e. for displaying in 'confirmed events')
    """
    now = datetime.date.today()
    time_difference = target_date - now

    # Calculate hours, days, and weeks
    hours = int(time_difference.total_seconds() // 3600)
    days = time_difference.days
    weeks = days // 7

    if hours < 24:
        return f"{hours}h"
    elif days < 7:
        return f"{days}d"
    else:
        return f"{weeks}w"