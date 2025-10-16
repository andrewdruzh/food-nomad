from django.urls import path, re_path
from reservation import views


urlpatterns = [
    path('reservation/guest/', views.list_reservations_guest, name='list-reservations-guest'),
    path('reservation/create/<uuid:pk>', views.create_reservation, name='create-reservation'),
    path('reservation/update/<uuid:pk>', views.update_reservation, name='update-reservation'),
    path('reservation/delete/<uuid:pk>', views.delete_reservation, name='delete-reservation'),
    path('reservation/detail/<uuid:pk>', views.reservation_detail, name='reservation-detail'),
    path('reservation/confirm/', views.confirm_reservation, name='confirm-reservation'),
]

events = [
    path('event/list/', views.list_events_host, name='list-events-host'),
    path('event/detail/<uuid:pk>/<int:year>/<int:month>/<int:day>', views.event_detail, name='event-detail-host'),
]

htmx_urlpatterns = [
    path('reservation/hx/list/<uuid:pk>/<int:year>/<int:month>/<int:day>/', views.hx_list_reservation, name='hx-list-reservation'),
    path('reservation/hx/update-event-detail/<uuid:pk>/<int:year>/<int:month>/<int:day>/', views.hx_update_event_detail, name='hx-update-event-detail'),
    path('reservation/hx/filter-seats/', views.filter_seats_by_selected_date, name='filter-seats'),
    path('reservation/hx/confirm/<uuid:pk>', views.hx_confirm_reservation, name='hx-confirm-reservation'),
]

urlpatterns += htmx_urlpatterns + events
