from django.urls import path
from messaging.consumers import ChatroomConsumer


websocket_urlpatterns = [
    path("ws/messaging/chatroom/<uuid:dinner_id>/<uuid:reservation_id>/", ChatroomConsumer.as_asgi()),
    path("ws/messaging/chatroom/<uuid:dinner_id>/", ChatroomConsumer.as_asgi()),
]