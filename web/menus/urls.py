from django.urls import path
from menus import views

urlpatterns = [
    path('menus/', views.list_menus, name='list-menus'),
    path('menus/create/', views.create_menu_with_courses, name='create-menu'),
    path('menus/update/<uuid:pk>/', views.update_menu_with_courses, name='update-menu'),
    path('menus/delete/<uuid:pk>/', views.delete_menu, name='delete-menu'),
    path('menus/detail/<slug:slug>/<uuid:pk>/<str:as_modal>', views.menu_detail, name='menu-detail'),
    path('menus/picture/upload/<str:menu_id>/', views.upload_menu_picture, name='upload-menu-picture'),
    path('menus/create/old', views.create_menu_with_courses_old, name='create-menu-old')  # todo: legacy... to delete
]

hx_urlpatterns = [
    path('menuitem/selected/', views.query_course_info_on_selection, name='menuitem-selected'),
    path('menuitem/query-courses/', views.query_courses, name='query-courses'),
]

urlpatterns += hx_urlpatterns
