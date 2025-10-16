from django.core.exceptions import ObjectDoesNotExist
from django.db import models
from django.db.models import Q


class UserAddressQuerySet(models.QuerySet):
    def filter_by_user(self, user_id):
        try:
            return self.filter(email=user_id)
        except ObjectDoesNotExist:
            return None

    def get_home_address(self, user_id):
        try:
            return self.filter_by_user(user_id).get(address_type='h')
        except ObjectDoesNotExist:
            return None

    def get_billing_address(self, user_id):
        try:
            return self.filter_by_user(user_id).get(address_type='i')
        except ObjectDoesNotExist:
            return None

    def filter_dining_table_addresses(self, user_id):
        try:
            return self.filter_by_user(user_id).filter(Q(address_type='h') | Q(address_type='d'))
        except ObjectDoesNotExist:
            return None


class UserAddressManager(models.Manager):
    def get_queryset(self):
        return UserAddressQuerySet(self.model, using=self._db)

    def filter_by_user(self, user_id=None):
        return self.get_queryset().filter_by_user(user_id=user_id)

    def get_home_address(self, user_id=None):
        return self.get_queryset().get_home_address(user_id=user_id)

    def get_billing_address(self, user_id=None):
        return self.get_queryset().get_billing_address(user_id=user_id)

    def get_billing_address(self, user_id=None):
        return self.get_queryset().get_home_address(user_id=user_id)

    def filter_dining_table_addresses(self, user_id=None):
        return self.get_queryset().filter_dining_table_addresses(user_id=user_id)
