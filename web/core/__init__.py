# myapp/__init__.py
from core.celery import app as celery_app

"""
Import the Celery app to ensure it loads with Django
"""


__all__ = ('celery_app',)
