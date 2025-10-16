from django.db import models
from django.conf import settings
from django.core.cache import cache
from django.db.models import Q
from django.utils.timesince import timesince
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from messaging.managers.chat_message import ChatMessageManager

from dinner.models import Dinner
from main.models import UUIDBaseModel


class AbstractBaseMessage(UUIDBaseModel):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    msg_readers = models.ManyToManyField(settings.AUTH_USER_MODEL, through='MessageReadStatus', related_name='read_messages')

    objects = ChatMessageManager()

    class Meta:
        ordering = ['created_at']
        abstract = True


class IndividualChatRoom(UUIDBaseModel):
    host = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='host_conversations')
    guest = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='guest_conversations')

    dinner = models.ForeignKey(Dinner, on_delete=models.CASCADE)
    reservation = models.OneToOneField('reservation.Reservation', on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_message_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # Unique when reservation is not null
            models.UniqueConstraint(
                fields=['dinner', 'guest', 'reservation'],
                name='unique_dinner_guest_reservation',
                condition=Q(reservation__isnull=False)
            ),
            # Unique dinner and guest when reservation is null
            models.UniqueConstraint(
                fields=['dinner', 'guest'],
                name='unique_dinner_guest_no_reservation',
                condition=Q(reservation__isnull=True)
            )
        ]

    def __str__(self):
        return f"Individual conversation for: {self.dinner.name} with {self.guest.first_name}"


class GroupChatRoom(UUIDBaseModel):
    host = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='host_group_conversations')
    participants = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='group_conversations')  # Allows multiple participants

    dinner = models.ForeignKey(Dinner, on_delete=models.CASCADE)
    schedule = models.DateTimeField()
    reservations = models.ManyToManyField('reservation.Reservation')

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['dinner', 'schedule'],
                name='unique_event_date',
            ),
        ]

    def __str__(self):
        participant_list = ', '.join([user.email for user in self.participants.all()])
        return f"Group conversation for: {self.dinner} with {participant_list}"


class ChatMessages(AbstractBaseMessage):
    # Foreign keys to link the message to either an individual or group chat room
    individual_chat_room = models.ForeignKey(IndividualChatRoom, null=True, blank=True, on_delete=models.CASCADE,
                                             related_name='messages')
    group_chat_room = models.ForeignKey(GroupChatRoom, null=True, blank=True, on_delete=models.CASCADE,
                                        related_name='messages')

    def __str__(self):
        time_since = timesince(self.created_at, timezone.now())
        if self.individual_chat_room:
            return f"{self.author} in {self.individual_chat_room} {time_since} ago"
        elif self.group_chat_room:
            return f"{self.author} in {self.group_chat_room} {time_since} ago"
        else:
            return f"Message from {self.author} {time_since} ago"


class MessageReadStatus(models.Model):
    message = models.ForeignKey(ChatMessages, on_delete=models.CASCADE, related_name='read_status')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='read_message')
    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['message', 'user'],
                name='unique_message_user',
            ),
        ] # Ensure a user can't mark the same message as read twice

    def __str__(self):
        return f"{self.message.content} by {self.message.author} -> read by {self.user}"


"""
class EventChat(AbstractBaseMessage):
    event = models.ForeignKey(Reservation, on_delete=models.CASCADE, related_name='event_chat')

    def __str__(self):
        return f"{self.created_at}: {self.user} - {self.content}"


class GroupDinnerChat(AbstractBaseMessage):
    group_dinner = models.ForeignKey(GroupDinner, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.created_at}: {self.user} - {self.content}"
    
"""
