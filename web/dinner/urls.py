from django.urls import path
from dinner import views

urlpatterns = [
    # Dinner
    path('dinner/list/per-user/', views.list_dinners_user, name='list-dinners-per-user'),
    path('dinner/list/all/', views.list_dinners_as_table, name='list-dinners-as-table'),
    path('dinner/list/as-map/', views.list_dinners_as_map, name='list-dinners-as-map'),
    path('dinner/create/wizard/', views.CreateDinnerWizard.as_view(), name='create-dinner-wizard'),
    path('dinner/update/wizard/<uuid:pk>', views.CreateDinnerWizard.as_view(), name='update-dinner-wizard'),
    path('dinner/delete/<uuid:pk>', views.delete_dinner, name='delete-dinner'),
    path('dinner/detail/<slug:slug>/<uuid:pk>/', views.dinner_detail, name='dinner-detail'),
    path('dinner/detail/<uuid:pk>/<slug:slug>/', views.dinner_detail, name='dinner-detail-2'),
]

partials = [
    path('dinner/detail/partial/<slug:slug>/<uuid:pk>', views.dinner_detail_partial, name='dinner-detail-partial'),
    path('dinner/update/online-status/<uuid:pk>', views.update_dinner_online_status, name='update-dinner-online-status'),
]

urlpatterns += partials
