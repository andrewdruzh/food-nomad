from django.forms import ModelForm
from messaging.models import ChatMessages

class ChatMessageForm(ModelForm):

    class Meta:
        model = ChatMessages
        fields = ('content', 'author', 'individual_chat_room', 'group_chat_room')
        exclude = ('author', 'individual_chat_room', 'group_chat_room')
