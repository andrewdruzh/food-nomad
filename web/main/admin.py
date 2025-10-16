from django.contrib import admin
from django.contrib.contenttypes.models import ContentType

from main.models.user_activity import UserActivity


@admin.register(ContentType)
class ContentTypeAdmin(admin.ModelAdmin):
    list_display = ['id', 'app_label', 'model']
    search_fields = ['app_label', 'model']


@admin.register(UserActivity)
class UserActivityAdmin(admin.ModelAdmin):
    model = UserActivity
