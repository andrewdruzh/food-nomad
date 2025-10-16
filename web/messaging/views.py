from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render
from django.utils.translation import gettext_lazy as _
import logging

from dinner.models import Dinner
from messaging.models import IndividualChatRoom, GroupChatRoom, MessageReadStatus, ChatMessages
from messaging.forms import ChatMessageForm
from reservation.models import Reservation

logger = logging.getLogger(__name__)


@login_required(login_url='login')
def load_mailbox_redirect(request, dinner_id):
    pass


@login_required(login_url='login')
def load_inbox(request):
    """
    Loads a mailbox with available chatrooms
    """
    individual_chat_rooms = IndividualChatRoom.objects.filter(
        Q(host=request.user) | Q(guest=request.user)
    )

    group_chat_rooms = GroupChatRoom.objects.filter(
        Q(host=request.user) | Q(participants=request.user)
    )

    if request.htmx:
        template = 'messaging/partials/_inbox.html'
    else:
        template = 'messaging/mailbox.html'

    context = {
        'title': _('inbox'),
        'chat_rooms': individual_chat_rooms,
        'grp_chat_rooms': group_chat_rooms,
    }

    return render(request, template, context)


@login_required(login_url='login')
def load_chatroom(request, dinner_id, reservation_id=None):
    """
    Initial load of a chatroom using wsgi (synchronous http). After this, asgi is taking over.
    """

    if request.htmx:
        template_name = 'messaging/partials/chatbox.html'
    else:
        template_name = 'messaging/chatbox.html'

    logger.debug(f"load individual chat room: {reservation_id} / template_name: {template_name}")


    # retrieve dinner instance to create new or retrieve existing chatroom
    if reservation_id in ['', 'None', None]:
        reservation = None
        dinner = Dinner.objects.get_dinner_by_id(dinner_id=dinner_id)

        reservations = Reservation.objects.filter_reservations_by_guest_and_dinner(guest=request.user, dinner=dinner, filter_type='future')
        if reservations:
            if reservations.exists():
                # todo: I can't remember the purpose of this code
                pass

    else:
        reservation = Reservation.objects.get_reservation_by_id(reservation_id=reservation_id)
        dinner = Dinner.objects.get_dinner_by_id(dinner_id=reservation.dinner.id)

    chat_form = ChatMessageForm(request.POST or None)

    if reservation is None:

        # If no reservation, find chatroom by dinner and check if user is either host or guest
        chatroom = IndividualChatRoom.objects.filter(
            dinner=dinner
        ).filter(
            Q(guest=request.user) | Q(host=request.user)
        ).first()

        if not chatroom and dinner.host != request.user:
            # If no chatroom exists, create a new one
            chatroom = IndividualChatRoom.objects.create(dinner=dinner, host=dinner.host, guest=request.user)
    else:
        # If reservation exists, find chatroom by reservation and ensure user is either guest or host
        chatroom = IndividualChatRoom.objects.filter(
            reservation=reservation
        ).filter(
            Q(guest=request.user) | Q(host=request.user)
        ).first()

        if not chatroom.dinner:
            chatroom.dinner = dinner
            chatroom.save()
        if not chatroom and dinner.host != request.user:
            chatroom, created = IndividualChatRoom.objects.get_or_create(dinner=dinner, guest=request.user, host=dinner.host)
            if not chatroom.reservation:
                chatroom.reservation = reservation
                chatroom.save()

    messages = chatroom.messages.all()

    """
    # Step 1: Filter messages that are unread and not authored by the requesting user
    unread_messages = chatroom.messages.filter(
        read_statuses__isnull=True,  # Check if the message has no read status (unread)
    ).exclude(author=request.user) # Exclude messages sent by the current user

    # Step 2: Prepare a list of MessageReadStatus instances to be created
    read_statuses = [
        MessageReadStatus(
            message=message,
            user=request.user,
        )
        for message in unread_messages
    ]

    # Step 3: Bulk create read statuses in a single query
    MessageReadStatus.objects.bulk_create(read_statuses, ignore_conflicts=True)
    """
    if request.POST:
        if chat_form.is_valid():
            message = chat_form.save(commit=False)
            message.author = request.user
            message.individual_chat_room = chatroom
            message.save()

            if request.htmx:
                context = {
                    "message": message,
                    "user": request.user,
                }

                template_name = 'messaging/partials/chat_message.html'

                return render(request, template_name, context)

    context = {
        'dinner': dinner,
        'reservation': reservation,
        'chat_room': chatroom,
        'chat_messages': messages,
        'chat_form': chat_form,
        'title': _("chatroom")
    }

    return render(request, template_name, context)
