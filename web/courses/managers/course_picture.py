from django.core.exceptions import ObjectDoesNotExist
from django.db import models


class CoursePictureQuerySet(models.QuerySet):
    def get_by_id(self, pk=None):
        try:
            return self.get(id=pk)
        except ObjectDoesNotExist:
            return None

    def filter_by_course(self, course=None):
        if course is None:
            return None
        try:
            return self.filter(course=course)
        except ObjectDoesNotExist:
            return None


class CoursePictureManager(models.Manager):
    def get_queryset(self):
        return CoursePictureQuerySet(self.model, using=self._db)

    def get_by_id(self, course_pic_id=None):
        return self.get_queryset().get_by_id(pk=course_pic_id)

    def filter_by_course(self, course=None):
        return self.get_queryset().filter_by_course(course=course)
