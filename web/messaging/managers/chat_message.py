'''
file: messaging/managers/chat_message.py
'''

from django.apps import apps
from django.db import models
from django.db.models import Exists, OuterRef, Q
import logging


logger = logging.getLogger(__name__)


class ChatMessageQuerySet(models.QuerySet):
    def filter_unread_messages(self, message_id):
        MessageReadStatus = apps.get_model(app_label='messaging', model_name='MessageReadStatus')  # import SeatReservation model with get_model function to avoid circular imports.
        # Query messages that have no associated MessageReadStatus
        unread_messages = self.annotate(
            has_been_read=Exists(
                MessageReadStatus.objects.filter(
                    message=OuterRef('pk')  # Reference each ChatMessages instance
                )
            )
        ).filter(has_been_read=False)  # Only include messages that haven't been read

        return unread_messages

    def unread_messages_for(self, user=None, chatroom=None):
        assert all([user, chatroom]), "No instance provided for 'user' or 'chatroom'"

        messages_qs = self.get_queryset().exclude(author=user)

        if chatroom:
            messages_qs = messages_qs.filter(
                Q(individual_chat_room=chatroom) | Q(group_chat_room=chatroom)
            )

        return messages_qs.exclude(read_status__user=user)

    def has_unread_messages(self, user=None, chatroom=None):
        return self.unread_messages_for(user, chatroom).exists()


class ChatMessageManager(models.Manager):
    def get_queryset(self):
        return ChatMessageQuerySet(self.model, using=self._db)

    def filter_unread_messages(self, message_id):
        return self.get_queryset().filter_unread_messages(message_id=message_id)

    def unread_messages_for(self, user, chatroom):
        return self.get_queryset().unread_messages_for(user=user, chatroom=chatroom)

    def has_unread_messages(self, user, chatroom):
        return self.get_queryset().has_unread_messages(user=user, chatroom=chatroom)
