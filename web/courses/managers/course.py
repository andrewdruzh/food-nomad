from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.db import models
from django.db.models import Q
from django.forms import BaseModelForm
from django.utils.text import slugify
import logging


logger = logging.getLogger(__name__)


class CourseQuerySet(models.QuerySet):
    def filter_by_name(self, search_text=None):
        if search_text is None:
            return None
        try:
            return self.filter(name__icontains=search_text)
        except ObjectDoesNotExist:
            return None

    def get_by_id(self, pk=None):
        if pk is None:
            return None
        try:
            return self.get(id=pk)
        except ObjectDoesNotExist:
            return None
        except ValidationError as err:
            logger.error(f"ValidationError in QuerySet: {err}")
            return None

    def filter_by_creator(self, creator=None):
        try:
            return self.filter(creator=creator)
        except ObjectDoesNotExist:
            return

    def filter_public_courses(self):
        return self.filter(public=True)

    def filter_user_and_public_courses(self, user_id=None):
        try:
            result = self.filter(Q(creator=user_id) | Q(public=True)).order_by("public", "name")
            return result
        except ObjectDoesNotExist:
            return


    def create_or_update_course(self, course_data, user):
        """
        Warning: this function does not handle requests. Instead, this function saves or updates courses.
        """
        if isinstance(course_data, BaseModelForm):
            if not course_data.is_valid():
                raise ValueError("[CourseManager] Cannot create or update: form is invalid")
            course_data = course_data.cleaned_data
        else:
            assert isinstance(course_data, dict), f"course_data must be a dict or Form; got {type(course_data)}"

        course_id = course_data.get('course_id')
        update_course = course_data.get('update_course')
        created = False

        course_form_data = {
            'name': course_data.get("course_name"),
            'slug': slugify(course_data.get("course_name")),
            'description': course_data.get("description"),
            'type': course_data.get("course_type"),
            'price': course_data.get("price"),
            'creator': user,
        }

        if all([course_id, update_course is True]):
            """
            case 1) course exists and user wants to update menu item & the course
            """
            course, created = self.update_or_create(id=course_id, defaults=course_form_data)

        elif all([course_id, update_course is False]):
            """
            case 2) course exists and user only wants to update menu item
            """
            course = self.get_by_id(pk=course_id)

        else:
            """
            case 3) course does not exist.
            """
            course = self.create(**course_form_data)
            created = True

        if created:
            # Save the course tags M2M field, if course was updated or newly created
            tags_data = course_data.get('tags')
            course.tags.clear()
            course.tags.set(tags_data)

        return course, created


class CourseManager(models.Manager):
    def get_queryset(self):
        return CourseQuerySet(self.model, using=self._db)

    def filter_by_name(self, search_text):
        return self.get_queryset().filter_by_name(search_text=search_text)

    def get_by_id(self, course_id=None):
        return self.get_queryset().get_by_id(pk=course_id)

    def filter_by_creator(self, creator=None):
        return self.get_queryset().filter_by_creator(creator=creator)

    def filter_public_courses(self):
        return self.get_queryset().filter_public_courses()

    def filter_user_and_public_courses(self, creator_id=None):
        return self.get_queryset().filter_user_and_public_courses(user_id=creator_id)

    def create_or_update_course(self, course_data, user=None):
        return self.get_queryset().create_or_update_course(course_data, user)
