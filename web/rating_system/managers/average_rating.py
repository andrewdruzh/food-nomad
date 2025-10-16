from django.db import models
from django.db.models import F, Avg
from django.contrib.contenttypes.models import ContentType
import logging

logger = logging.getLogger(__name__)


class AverageRatingQuerySet(models.QuerySet):

    def get_content_type_for_model(self, instance):
        """
        returns the content type for a model instance
        use from 'main.src.utils import get_content_type' alternatively

        instance: model instance
        """
        content_type = ContentType.objects.get_for_model(instance)

        return content_type

    def get_overall_average_rating_by_instance(self, instance):
        """
        instance: reviewed instance. i.e. Dinner, Menu, Course, User, etc.
        """

        if instance is None:
            return None

        content_type = self.get_content_type_for_model(instance)

        qs = self.filter(
            content_type=content_type,
            object_id=instance.id
        )

        try:
            total_sum = sum(rating.review_sum for rating in qs)
            total_count = sum(rating.review_count for rating in qs)

            overall_avg = total_sum / total_count

            return overall_avg

        except ZeroDivisionError as err:
            return 0

        except Exception as err:
            logger.error(f"Unknown error occured: {err}")

    def get_total_amount_of_ratings(self, instance):
        content_type = self.get_content_type_for_model(instance)

        qs = self.filter(
            content_type=content_type,
            object_id=instance.id
        )

        if instance is None:
            return None

    def average_rating_for_model(self, model_instance, object_id):
        average = self.get_for_model(model_instance, object_id).aggregate(average=Avg(F('review_sum') / F('review_count')))
        return average['average']


class AverageRatingManager(models.Manager):
    def get_queryset(self):
        return AverageRatingQuerySet(self.model, using=self._db)

    def get_overall_average_rating_by_instance(self, instance=None):
        """
        i.e. Dinner, Menu, Course, User, etc.
        """
        return self.get_queryset().get_overall_average_rating_by_instance(instance=instance)

    def get_total_amount_of_ratings(self, instance=None):
        """
        i.e. Dinner, Menu, Course, User, etc.
        """
        return self.get_queryset().get_total_amount_of_ratings(instance=instance)
