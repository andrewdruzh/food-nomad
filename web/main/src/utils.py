from django.contrib.contenttypes.models import ContentType
from django.db import models
import uuid
import secrets


def get_content_type(content_type):
    if isinstance(content_type, models.Model):
        return ContentType.objects.get_for_model(content_type)
    elif isinstance(content_type, int):
        return ContentType.objects.get(pk=content_type)
    elif isinstance(content_type, uuid.UUID):
        return ContentType.objects.get(pk=str(content_type))
    elif isinstance(content_type, str):
        try:
            uuid_obj = uuid.UUID(content_type)
            return ContentType.objects.get(pk=str(uuid_obj))
        except ValueError:
            return ContentType.objects.get(model=content_type.lower())
    elif isinstance(content_type, ContentType):
        return content_type
    else:
        raise ValueError("content_type must be an integer, UUID, string, model class, or ContentType instance.")


def generate_secret_key(length=50):
    length = int(length)

    # Generate a 50-character random secret key
    secret_key = ''.join(secrets.choice('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@$%^&*(-_+)') for _ in range(length))

    return secret_key

