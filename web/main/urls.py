from django.conf import settings
from django.contrib import admin
from django.urls import path, include
from main import views

import debug_toolbar

urlpatterns = [
    # landing page
    path('', views.home, name='home'),

    # Cockpit
    path('set-user-mode/str:mode', views.set_user_mode, name="set-user-mode"),
    path('dining-room/', views.dining_room_control_center, name='dining-room-control-center'),
    path('host-cockpit/', views.host_cockpit, name='host-cockpit'),
    path('host-cockpit/manage-all/', views.manage_all, name='manage-all'),
    path('host-cockpit/manage-creations/', views.manage_creations, name='manage-creations'),
    path('host-cockpit/manage-venues/', views.manage_venues, name='manage-venues'),


    # main pages
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('cookie-consent/', views.cookie_consent, name='cookie-consent'),
    path('disclaimer/', views.disclaimer, name='disclaimer'),
    path('privacy/', views.privacy, name='privacy'),

    # spam + recaptcha
    path('success/', views.recaptcha_spam_bot, name='recaptcha-spam-bot'),

    # status pages
    path('success-page/', views.success_page, name='success-page')
]

urlpatterns += [
    # django apps & 3rd party apps urls
    path(f'{settings.ADMIN_URL}/defender/', include('defender.urls')),  # django-defender admin
    path('__debug__/', include(debug_toolbar.urls)),  # debug-toolbar
    path('ckeditor/', include('ckeditor_uploader.urls')),  # CKEditor
]

urlpatterns += [
    # path('admin/', admin.site.urls),
    path(f'{settings.ADMIN_URL}/', admin.site.urls),
]
