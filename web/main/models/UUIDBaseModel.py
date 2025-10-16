from django.db import models
from uuid import uuid4


class UUIDBaseModel(models.Model):
    id = models.UUIDField(default=uuid4, editable=False, primary_key=True)

    class Meta:
        abstract = True
