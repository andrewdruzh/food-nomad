"""
tutorial for change & reset password: https://dev.to/yahaya_hk/password-reset-views-in-django-2gf2
"""

from django.urls import path
from django.contrib.auth import views as auth_views
from user import views


urlpatterns = [
    # register user & confirm email address
    path('user/register/', views.register_user, name='register'),
    path('user/register/verify-email-address/<uidb64>/<token>', views.activate_email_address, name='activate-email-address'),
    path('user/register/resend-verification-email/', views.resend_verification_email, name='resend_verification_email'),
    # login & logout user
    path('user/login/', views.login_user, name='login'),
    path('user/login/max-failed-login', views.failed_login_lockout, name='max-failed-login'),
    path('user/logout/', views.logout_user, name='logout'),
    path('user/delete/<str:pk>', views.delete_user, name='delete-user'),
    # change password
    path('password/change/', auth_views.PasswordChangeView.as_view(template_name='user/password/change_password_form.html', success_url='password/reset/complete/'), name='change_password'),
    # reset password
    path('password/reset/', views.CustomPasswordResetView.as_view(template_name='user/password/password_reset.html'), name='reset_password'),
    path('password/reset/sent/', auth_views.PasswordResetDoneView.as_view(template_name='user/password/password_reset_sent.html'), name='password_reset_done'),
    path('password/reset/<uidb64>/<token>', auth_views.PasswordResetConfirmView.as_view(template_name='user/password/password_reset_form.html'), name='password_reset_confirm'),
    path('password/reset/complete/', auth_views.PasswordResetCompleteView.as_view(template_name='user/password/password_reset_complete.html'), name='password_reset_complete'),

]
