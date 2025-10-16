# file: /messaging/tasks.py

from celery import shared_task
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache, caches
from django.core.mail import send_mail
import logging
from messaging.models import ChatMessages

User = get_user_model()
logger = logging.getLogger(__name__)
message_cache = caches['message_tracking']


@shared_task
def sync_last_message_at():
    pass


@shared_task
def send_initial_notification():
    """
    Sends a notification e-mail if user is marked as "inactive" or is not present in Redis.
    """
    # query unread messages
    unread_messages = ChatMessages.objects.filter()
    # determine chatroom
    # add chat participants (i.e. users) to list
    # exclude author from list
    # notify recipient by mail
    pass


@shared_task
def send_followup_notification(user_id):
    pass


@shared_task
def notify_unread_messages():
    # Find all users who have unread messages by looking at the Redis keys
    user_ids_with_unread = [
        key.split(':')[1] for key in cache.keys("user_unread:*")
    ]

    for user_id in user_ids_with_unread:
        user = User.objects.get(id=user_id)

        # Only send notification if the user is offline
        if cache.get(f"user_status_{user.id}") != "online":
            # Count unread messages for the user
            unread_count = ChatMessages.objects.filter(receiver=user, is_read=False).count()

            if unread_count > 0:
                # Send an email notification
                send_mail(
                    subject="You have new messages",
                    message=f"You have {unread_count} new messages in your inbox. Please log in to check them.",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                )
