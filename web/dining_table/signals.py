"""
signal to automate seat creation, update, deletion
"""
import logging
from django.db import transaction
from django.db.models import Max
from django.dispatch import receiver
from django.db.models.signals import post_save

from .models import DiningTable, Seat

logger = logging.getLogger(__name__)

@receiver(post_save, sender=DiningTable)
def create_seats(sender, instance: DiningTable, created: bool, update_fields=None, raw=False, **kwargs):
    """
    Keep Seat rows in sync with DiningTable.total_seats.
    - When increasing total_seats: append seats with sequential nr.
    - When decreasing total_seats: remove highest-numbered seats first.

    Works within a database transaction to avoid race conditions and performs bulk
    operations for efficiency. Reacts only when a `DiningTable` instance is created
    or when the `total_seats` attribute changes.

    Args:
        sender: The model class that triggered the signal.
        instance: The specific instance of the `DiningTable` model that has triggered
            the signal.
        created: A boolean indicating if the instance was created (True) or updated (False).
        update_fields: The set of fields that were updated, or None if the signal was
            caused by an instance creation. Used to check if `total_seats` was
            modified.
        raw: A boolean indicating if the instance is being saved as part of a fixture
            import (True) or a normal operation (False). Prevents the signal from
            running during fixture imports.
        **kwargs: Additional keyword arguments passed from the signal dispatcher.
    """
    if raw:  # prevents signals from running during loaddata (fixture import).
        return

    # Optional: only react when created or when total_seats changed
    # update_fields is None when created, otherwise it contains the changed fields
    if update_fields is not None and 'total_seats' not in update_fields and not created:
        return

    expected_seat_count = instance.total_seats or 0

    # Work inside a transaction to avoid races
    with transaction.atomic():
        existing_qs = Seat.objects.select_for_update().filter(dining_table=instance)

        created_count = existing_qs.count()
        diff = expected_seat_count - created_count
        logger.debug(f"[dining_table signal] table_id={instance.pk} seats_created={created_count} seats_expected={expected_seat_count} diff={diff}")

        if diff == 0:
            return

        if diff > 0:
            # Find current max seat number to continue sequence
            max_nr = existing_qs.aggregate(m=Max('nr'))['m'] or 0
            new_seats = [
                Seat(dining_table=instance, nr=nr)
                for nr in range(max_nr + 1, max_nr + diff + 1)
            ]
            Seat.objects.bulk_create(new_seats)
            logger.debug(f"[dining_table signal] created {diff} seats for table_id={instance.pk}")
        else:  # diff < 0 -> delete extras, highest-numbered first
            to_delete_ids = list(
                existing_qs.order_by('-nr').values_list('id', flat=True)[:abs(diff)]
            )
            Seat.objects.filter(id__in=to_delete_ids).delete()
            logger.debug(f"[dining_table signal] deleted {abs(diff)} seats for table_id={instance.pk}")
