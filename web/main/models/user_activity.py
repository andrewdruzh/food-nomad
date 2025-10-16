from django.db import models
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from main.models import UUIDBaseModel
from main.managers.user_activity import UserActivityManager


class UserActivity(UUIDBaseModel):
    # User information
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    # Request information
    ip_address = models.GenericIPAddressField()
    url_requested = models.URLField(max_length=1024)
    timestamp = models.DateTimeField(default=timezone.now)
    http_method = models.CharField(max_length=10)
    http_referer = models.CharField(max_length=1024, blank=True, null=True)

    # Additional headers or info
    user_agent = models.CharField(max_length=256, blank=True, null=True)
    session_key = models.CharField(max_length=40, blank=True, null=True)

    # Object being interacted with, if any (optional)
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    object_id = models.UUIDField(null=True, blank=True)  # Uses UUIDs for object identification
    content_object = GenericForeignKey('content_type', 'object_id')

    # New fields to manage aggregated user activity within a time window
    access_count = models.IntegerField(default=1)  # Tracks number of times a resource is accessed within the window
    window_start = models.DateTimeField(auto_now_add=True)  # Time when the current window started

    # Managers
    objects = UserActivityManager()

    def __str__(self):
        # Enhanced string representation to include access count and window start time
        user_display = self.user if self.user else 'Anonymous'
        return f"{user_display} accessed {self.url_requested} from {self.ip_address} {self.access_count} times since {self.window_start.strftime('%Y-%m-%d %H:%M:%S')}"

    @classmethod
    def get_daily_user_requests(cls, date, user):
        """ Get the number of requests by the same user on a given date """
        return cls.objects.filter(
            timestamp__date=date,
            user=user
        ).count()

    class Meta:
        verbose_name_plural = "User Activities"
        ordering = ['-timestamp']