import logging
import json
from asgiref.sync import async_to_sync, sync_to_async
from channels.generic.websocket import WebsocketConsumer
from django.db.models import Q
from django.contrib.auth import get_user_model
from django.core.cache import caches
from django.shortcuts import get_object_or_404
from django.utils.text import slugify
from django.template.loader import render_to_string
from django.utils import timezone
from main.src.user_status import set_user_status, get_user_status, mark_user_inactive

from messaging.models import IndividualChatRoom, ChatMessages, MessageReadStatus
from reservation.models import Reservation

logger = logging.getLogger(__name__)
User = get_user_model()
message_cache = caches['message_tracking']


class ChatroomConsumer(WebsocketConsumer):

    def connect(self):
        print("WS PATH:", self.scope['path'])
        print("WS URLROUTE KWARGS:", self.scope['url_route']['kwargs'])
        try:
            self.user = self.scope['user']
            self.dinner = self.scope['url_route']['kwargs'].get('dinner_id', None)
            self.reservation = self.scope['url_route']['kwargs'].get('reservation_id', None)

            if self.reservation == "None":
                self.reservation = None

            if not self.user.is_authenticated:
                self.close(code=4001)  # Close if user is not authenticated
                return

            # check if any reservations exist
            reservations = Reservation.objects.filter_reservations_by_guest_and_dinner(guest=self.user, dinner=self.dinner, filter_type='future')

            # Handle case when reservation_id is 'None' or actually None
            if self.reservation in ['None', None]:
                try:
                    self.chatroom = IndividualChatRoom.objects.filter(dinner_id=self.dinner, reservation__isnull=True).filter(Q(host=self.user) | Q(guest=self.user)).first()
                except Exception as err:
                    logger.error(f"Unexpected error: {err}, {self.user}")

                # Create unique room group name based on dinner and reservation (if exists)
                self.room_group_name = slugify(f"{self.chatroom.dinner.name}")[:100]  # todo: how can I make this more robust. is it enough to us self.chatroom.id?

            else:
                self.chatroom = get_object_or_404(IndividualChatRoom, dinner_id=self.dinner, reservation=self.reservation)
                # Create unique room group name based on dinner and reservation (if exists)
                self.room_group_name = slugify(f"{self.chatroom.dinner.name}_{self.reservation}")[:100]

            logger.debug(f"WebSocket Connected: user -> {self.user}, chatroom -> {self.chatroom}, reservation -> {self.reservation}, chatroom name -> {self.room_group_name}")

            # Add this consumer to the room group
            async_to_sync(self.channel_layer.group_add)(
                self.room_group_name,
                self.channel_name
            )

            logger.debug(f"Channel Layer content: {dir(self.channel_layer)}")

            self.accept()

            # Set status to 'online' upon connection
            set_user_status(self.user.id, 'online')

        except Exception as e:
            # Log the error and close the WebSocket connection gracefully if something fails
            logger.error(f"WebSocket connection error: {e}", exc_info=True)
            self.close(code=4000)  # Closing with a custom error code

    def disconnect(self, close_code):
        if self.user.is_authenticated:
            async_to_sync(self.channel_layer.group_discard)(
                self.room_group_name,
                self.channel_name
            )

            set_user_status(user_id=self.user.id, status='inactive')

    def receive(self, text_data=None, bytes_data=None):
        assert(self.chatroom), f"Error: {self.chatroom} was not provided"

        # Validate the incoming message data
        try:
            text_data_json = json.loads(text_data)
            content = text_data_json.get('content', None)

            if not content:
                logger.error(f"Message content is missing.", exc_info=True)
                return

            action = text_data_json.get('action', None)
            message_id = text_data_json.get('message_id', None)
            user_id = text_data_json.get('user_id', None)

            logger.debug(f"WS Action: {action}, {message_id}")

            if action == 'mark_as_read' and message_id and user_id:
                async_to_sync(self.mark_message_as_read)(message_id, user_id)
            elif action == 'mark_as_read':
                logger.warning(f"No message_id or user_id variable was provided.")

        except json.JSONDecodeError as err:
            logger.error(f"Invalid JSON data received: {err}")

        try:
            logger.debug(f"saving message...")
            # Create a new chat message
            chat_message = ChatMessages.objects.create(
                author=self.user,
                content=content,
                individual_chat_room=self.chatroom,
            )
            logger.debug(f"Chat message saved!")

        except Exception as e:
            logger.error(f"saving message failed: {e}")
            return

        # Send message to room group
        async_to_sync(self.channel_layer.group_send)(
            self.room_group_name,
            {
                'type': 'message_handler',
                'message_id': str(chat_message.id),
            }
        )

    def message_handler(self, event):
        # Retrieve the message ID from the event
        message_id = event['message_id']
        chat_message = ChatMessages.objects.get(id=message_id)
        context = {
            "message": chat_message,
            "user": self.user,
        }

        # Render the message to HTML
        html = render_to_string("messaging/partials/chat_message_hx_swap_oob.html", context=context)

        # data expires after 30 minutes (1800 seconds)) todo: what is this for?
        self.chatroom

        if self.user == chat_message.individual_chat_room.host:
            user_id = chat_message.individual_chat_room.guest
        else:
            user_id = chat_message.individual_chat_room.host

        message_cache.set(f'{message_id}', user_id, timeout=1800)

        logger.debug(f"sending message back to DOM")
        # Send HTML back to the client
        self.send(text_data=html)

    @sync_to_async
    def mark_message_as_read(self, message_id, user_id):
        try:
            message = ChatMessages.objects.get(id=message_id)
            user = User.objects.get(id=user_id)

            # Check if a read status already exists for this user and message
            read_status, created = MessageReadStatus.objects.get_or_create(
                message=message,
                user=user,
                defaults={'read_at': timezone.now()}
            )

            # If the entry already existed, no need to update it; otherwise, notify the group
            if created:
                # todo: what is the sense of this?
                async_to_sync(self.channel_layer.group_send)(
                    self.room_group_name,
                    {
                        'type': 'message_read',
                        'message_id': message_id,
                        'user_id': user_id,
                        'read_at': read_status.read_at.isoformat()
                    }
                )

        except (ChatMessages.DoesNotExist, User.DoesNotExist):
            logger.error("Database Error: Chat Message or User does not exist.")

    def message_read(self, event):
        # todo: is this necessary? what should it do in the frontend
        message_id = event.get('message_id', None)
        user_id = event.get('user_id', None)
        read_at = event.get('read_at', None)

        # Send message to WebSocket
        self.send(text_data=json.dumps({
            'type': 'message_read',
            'message_id': message_id,
            'user_id': user_id,
            'read_at': read_at,
        }))
