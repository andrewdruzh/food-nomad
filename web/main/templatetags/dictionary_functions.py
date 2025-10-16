from django import template
from django.conf import settings
from django.utils.translation import gettext_lazy as _
import datetime
import logging

register = template.Library()
logger = logging.getLogger(__name__)


@register.filter
def get_class_name(obj):
    """
    Takes an instance and returns its model class name
    """
    try:
        return obj._meta.verbose_name.title()
    except AttributeError as err:
        logger.error(f"AttributeError: {err}. You might not referencing the right form")
    except Exception as err:
        logger.error(f"Unexpected error in get_class_name: {obj}, {err}")


@register.filter
def number_to_weekday(day_number, abbreviate=False):
    """
    Convert day number to weekday
    """
    if abbreviate:
        days_of_week = [_('mon'), _('tue'), _('wed'), _('thu'), _('fri'), _('sat'), _('sun')]
    else:
        days_of_week = [_('monday'), _('tuesday'), _('wednesday'), _('thursday'), _('friday'), _('saturday'), _('sunday')]
    if 1 <= day_number <= 7:
        return days_of_week[day_number - 1]
    return ''


@register.filter
def get_from_hour(dictionary, key):
    """
    return value for key or none...
    """
    instance = dictionary.get(key)
    from_hour = instance.from_hour
    return from_hour


@register.filter
def get_to_hour(dictionary, key):
    """
    return value for key or none...
    """
    instance = dictionary.get(key)
    to_hour = instance.to_hour
    if not to_hour:
        to_hour = datetime.time(hour=0, minute=0)
    return to_hour


@register.simple_tag
def get_environment():
    """
    returns 'dev', 'prod' or 'test'
    """

    return settings.ENVIRONMENT


@register.simple_tag
def get_environment_url(url):
    """
    returns 'dev', 'prod' or 'test'
    """
    env = settings.ENVIRONMENT

    environments = {
        'dev': '',
        'test': 'testnomad/',
        'prod': '',
    }

    result = "/" + environments[env] + url.lstrip("/")

    return result


@register.simple_tag
def set_title():
    """
    Set the website title according to the environment
    """
    environment = getattr(settings, 'ENVIRONMENT', 'dev')

    if environment == 'prod':
        return 'Food Nomad'
    elif environment == 'test':
        return 'test_Food Nomad'
    else:
        return 'dev_Food Nomad'


@register.filter
def choice_display(field):
    """
    Returns a dictionary with display value and description for a choice field or ModelChoiceField.
    """
    result = {
        'display': '',
        'description': ''
    }

    if field.value() is None:
        logger.info(f"choice_display -> field value is None: {field.value()}")
        return result

    if hasattr(field, 'field') and hasattr(field.field, 'queryset'):
        # It's a ModelChoiceField
        try:
            attribute = field.field.queryset.get(pk=field.value())
            result['display'] = attribute.name
            result['description'] = attribute.description
        except (field.field.queryset.model.DoesNotExist, ValueError, TypeError) as e:
            logger.warning(f"choice_display -> ModelChoiceField value does not exist: {field.value()}, error: {e}")
            result['display'] = field.value()
    elif hasattr(field, 'field') and hasattr(field.field, 'choices'):
        # It's a ChoiceField
        choices_dict = dict(field.field.choices)
        result['display'] = choices_dict.get(field.value(), 'Unknown')
    else:
        logger.debug("choice_display -> Else dict Funciton")
        result['display'] = 'Unknown'

    return result

