from django.urls import path
from user_profile import views


urlpatterns = [
    path('profile/<uuid:pk>/', views.user_profile_detail, name='user-profile-detail'),
    path('profile/cockpit/', views.user_profile_cockpit, name='user-profile-cockpit'),
    path('profile/update/', views.update_user_profile, name='update-user-profile'),
    path('profile/address/create/', views.create_address, name='create-address-bak'),
    path('profile/address/detail/<str:pk>', views.address_detail, name='address-detail'),
    path('profile/address/update/<str:pk>', views.update_address, name='update-address'),
    path('profile/address/delete/<str:pk>', views.delete_address, name='delete-address'),
]

htmx_urlpatterns = [
    path('profile/hx/user-information/', views.hx_user_information, name='hx-user-information'),
    path('profile/hx/skills-and-interests/', views.hx_skills_and_interests, name='hx-skills-and-interests'),
    path('profile/hx/upload-profile-picture', views.hx_upload_profile_picture_cropped, name='hx-upload-profile-picture'),
    path('profile/hx/load-profile-picture', views.hx_load_profile_picture, name='load-profile-picture'),
    path('profile/hx/create-address/', views.create_address, name='hx-create-address'),
    path('profile/hx/list-addresses/', views.list_addresses, name='list-addresses'),
]

urlpatterns += htmx_urlpatterns
