from django.urls import path
from dining_table import views


urlpatterns = [
    # Venue
    path('dining-venue/', views.list_dining_venue, name='list-dining-venue'),
    path('dining-venue/create/', views.create_dining_venue, name='create-dining-venue'),
    path('dining-venue/update/<str:pk>/', views.update_dining_venue, name='update-dining-venue'),
    path('dining-venue/delete/<str:pk>/', views.delete_dining_venue, name='delete-dining-venue'),

    # Dining Table
    path('dining-table/', views.list_dining_tables, name='list-tables'),
    path('dining-table/create/', views.create_dining_table, name='create-table'),
    path('dining-table/update/<uuid:pk>', views.update_dining_table, name='update-table'),
    path('dining-table/delete/<uuid:pk>', views.delete_dining_table, name='delete-table'),
]

htmx_urlpatterns = [
    path('dining-venue/query-dining-venue/', views.query_dining_venue, name='query-dining-venue'),

]

urlpatterns += htmx_urlpatterns