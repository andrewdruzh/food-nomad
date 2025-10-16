from django.db import models
from django.utils.translation import gettext_lazy as _


class AddressType(models.TextChoices):
    HOME = 'h', _('home address')
    DINING_TABLE = 'd', _('dining table')
    INVOICE = 'i', _('invoice address')


class GenderList(models.TextChoices):
    MALE = 'm', _('male')
    FEMALE = 'f', _('female')
    DIVERSE = 'd', _('diverse')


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


class Status(models.IntegerChoices):
    # dinner.models.Dinner
    OFFLINE = 0, _('offline')
    ONLINE = 1, _('online')
    SUSPENDED = 2, _('suspended')


class ConfirmationStatus(models.IntegerChoices):
    # Ex ReservationStatus
    PENDING = 0, _('pending')
    CONFIRMED = 1, _('confirmed')
    DECLINED = 2, _('declined')


class SeatReservationStatus(models.IntegerChoices):
    AVAILABLE = 0, _('available')
    RESERVED = 1, _('reserved')
    BLOCKED = 2, _('blocked')


class PaymentMethods(models.IntegerChoices):
    CREDITCARD = 0, _('credit card')
    APPLEPAY = 1, _('apple pay')
    CASH = 2, _('cash')


class CourseType(models.TextChoices):
    # in menus.models.MenuItem

    APPETIZER = '10', _('appetizer')
    STARTER = '20', _('starter')
    MAIN = '30', _('main course')
    DESSERT = '40', _('dessert')

    SOUP = '21', _('soup')
    SALAD = '22', _('salad')

    PRIMO = '31', _('primo')
    PASTA = '32', _('pasta')

    SECONDO = '33', _('secondo')
    FISH = '34',  _('fish')
    MEAT = '35', _('meat')

    PIZZA = '36', _('pizza')
    HAMBURGER = '37', _('hamburger')

    CHEESE = '41', _('cheese')
    FRUITS = '42', _('fruits')
    CAKES = '43', _('cakes')
    ICE_CREAM = '44', _('ice cream')
    DIGESTIVE = '45', _('digestive')


class PreparationTime(models.IntegerChoices):
    NONE = 0, _('no preperation time')
    HALF_DAY = 6, _('6 hours')
    RESERVED = 12, _('12 hours')
    ONE_DAY = 24, _('1 day')
    TWO_DAYS = 48, _('2 days')
    THREE_DAYS = 72, _('3 days')