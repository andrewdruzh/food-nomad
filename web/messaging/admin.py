from django.contrib import admin
from messaging.models import IndividualChatRoom, GroupChatRoom, ChatMessages, MessageReadStatus


@admin.register(IndividualChatRoom)
class IndividualChatRoomAdmin(admin.ModelAdmin):
    list_display = ['host', 'guest', 'dinner', 'reservation']
    search_fields = ['host', 'guest', 'dinner', 'reservation']


@admin.register(GroupChatRoom)
class GroupChatRoomAdmin(admin.ModelAdmin):
    list_display = ['host', 'dinner']
    search_fields = ['host', 'dinner']


@admin.register(ChatMessages)
class ChatMessagesAdmin(admin.ModelAdmin):
    list_display = ['author', 'created_at', 'content', 'individual_chat_room', 'group_chat_room']
    search_fields = ['id', 'author', 'created_at', 'content']


@admin.register(MessageReadStatus)
class ChatMessagesAdmin(admin.ModelAdmin):
    list_display = ['user', 'message', 'read_at']
    search_fields = ['user', 'message', 'read_at']
