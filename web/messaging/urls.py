from django.urls import path

from messaging import views

urlpatterns = [
    path("messaging/inbox", views.load_inbox, name="load-inbox"),
    path("messaging/chatroom/<uuid:dinner_id>/", views.load_chatroom, name="load-chatroom-no-reservation"),
    path("messaging/chatroom/<uuid:dinner_id>/<uuid:reservation_id>/", views.load_chatroom, name="load-chatroom"),
]
