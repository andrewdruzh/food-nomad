from django.db import models
from main.src.utils import get_content_type


class ReviewQuerySet(models.QuerySet):
    def get_reviews_by_content_type(self, content_type, object_id):
        content_type = get_content_type(content_type)

        return self.filter(content_type=content_type, object_id=object_id)

    def get_total_reviews_by_instance(self, instance):
        if instance is None:
            return None

        ct = get_content_type(instance)

        return self.filter(content_type=ct, object_id=instance.id).count()


class ReviewManager(models.Manager):
    def get_queryset(self):
        return ReviewQuerySet(self.model, using=self._db)

    def get_reviews_by_content_type(self, content_type, object_id):
        return self.get_queryset().get_reviews_by_content_type(content_type=content_type, object_id=object_id)

    def get_total_reviews_by_instance(self, instance=None):
        return self.get_queryset().get_total_reviews_by_instance(instance=instance)
