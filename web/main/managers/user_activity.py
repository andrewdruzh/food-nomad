'''
file: main/managers/user_activity.py
'''

import datetime
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from datetime import timedelta
from ipware import get_client_ip


class UserActivityQuerySet(models.QuerySet):
    def save_user_activity(self, request=None, obj=None):

        # Check for valid request object and necessary attributes
        if request is None:
            raise ValueError("Request object is required to save user activity")
        if not hasattr(request, 'user'):
            raise ValueError("Request object must have a 'user' attribute")
        if not hasattr(request, 'META'):
            raise ValidationError("Request object must have a 'META' dictionary attribute")

        current_time = timezone.now()
        window_start_time = current_time - timedelta(minutes=10)  # Define a 10-minute window

        # Correctly parsing the HTTP_X_FORWARDED_FOR if available
        client_ip, is_routable = get_client_ip(request)

        # Prepare the activity dictionary
        activity_dict = {
            'user': request.user if not request.user.is_anonymous else None,
            'ip_address': client_ip,
            'url_requested': request.build_absolute_uri(),
            'http_method': request.method,
            'http_referer': request.META.get('HTTP_REFERER', ''),
            'user_agent': request.META.get('HTTP_USER_AGENT', ''),
            'session_key': request.session.session_key,
            'timestamp': current_time,  # Set the timestamp to the current time
            'window_start': current_time,  # Initialize window start for new records
            'access_count': 1  # Initialize access count for new records
        }

        # If an associated object is provided, link it using ContentType
        if obj:
            activity_dict['content_object'] = obj
            activity_dict['content_type'] = ContentType.objects.get_for_model(obj)
            activity_dict['object_id'] = obj.pk

        # Check if an existing activity within the window exists
        existing_activity = self.filter(
            user=activity_dict['user'],
            url_requested=activity_dict['url_requested'],
            window_start__gte=window_start_time
        ).first()

        if existing_activity:
            # Update existing record if found within the time window
            existing_activity.access_count += 1
            existing_activity.timestamp = current_time  # Update the timestamp to the current time
            existing_activity.save(update_fields=['access_count', 'timestamp'])
            return existing_activity
        else:
            # Create a new UserActivity instance if no existing record is found within the window
            new_activity = self.model(**activity_dict)
            new_activity.save()
            return new_activity


class UserActivityManager(models.Manager):
    def get_queryset(self):
        return UserActivityQuerySet(self.model, using=self._db)

    def save_user_activity(self, request=None, obj=None):
        return self.get_queryset().save_user_activity(request, obj)
