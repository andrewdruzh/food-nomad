# /messaging/celery.py
from __future__ import absolute_import, unicode_literals
from celery import Celery
from celery.schedules import crontab
from django.conf import settings
import os


# set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings.settings_dev')

app = Celery('core')

# Load task modules from all registered Django app configs.
app.config_from_object('django.conf:settings', namespace='CELERY')

# This will make sure the tasks are discovered automatically.
app.autodiscover_tasks()

# Configure the Celery beat schedule to run every 5 minutes
app.conf.beat_schedule = {
    'notify-unread-messages-every-5-minutes': {
        'task': 'myapp.tasks.notify_unread_messages',
        'schedule': crontab(minute='*/5'),  # Every 5 minutes
    },
}


# Adding Celery Beat Schedule (Periodic Tasks)
@app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    from messaging.tasks import sync_last_message_at, send_initial_notification
    # Calls `sync_last_message_at` every 60 seconds.
    sender.add_periodic_task(60.0, sync_last_message_at.s(), name='sync chatroom last_message_at every 60 seconds')

    # Schedule initial notification checks every 60 seconds (if desired).
    sender.add_periodic_task(60.0, send_initial_notification.s(), name='send notifications every 60 seconds')
