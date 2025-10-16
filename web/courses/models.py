'''
File: courses/models.py
Database model: courses
'''

from django.db import models, IntegrityError
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.db.models import Q
from django.urls import reverse
from django.utils.text import slugify

from taggit.models import GenericUUIDTaggedItemBase, TaggedItemBase
from main.models import UUIDBaseModel

from main.src.mixins.image_editing import ImageEditing
from main.src.mixins.image_editing import PathAndRename

from courses.managers.course import CourseManager
from courses.managers.course_picture import CoursePictureManager
from taggit.managers import TaggableManager

# Import Pic Formats
PIC_FORMATS = settings.PIC_FORMATS
IMG_UPLOAD_PATH = 'img/course/'


class CourseType(UUIDBaseModel):
    # Type of Course (i.e. Starter, Main, Desert, etc.)
    course_type = models.CharField(max_length=100)

    def __str__(self):
        return self.course_type


class Tag(GenericUUIDTaggedItemBase, TaggedItemBase):

    class Meta:
        verbose_name = _("tag")
        verbose_name_plural = _("tags")


class Course(UUIDBaseModel):
    # Individual name of a course (i.e. "Natschis Spezial Fondue")
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, blank=True, related_name='course_creator', on_delete=models.PROTECT)
    name = models.CharField(max_length=200, help_text=_('give your creation a creative name!'), blank=True)
    slug = models.SlugField(max_length=255, verbose_name=_("course slug"), blank=True)
    type = models.CharField(max_length=200, verbose_name=_("course type"), help_text=_("this is a default course/dish type."), blank=True)
    description = models.TextField(max_length=500,
                                   default='',
                                   verbose_name=_('course description'),
                                   help_text=_('add a default course/dish description.'),
                                   blank=True)
    language = models.CharField(max_length=2, choices=settings.LANGUAGES, default='en')
    price = models.IntegerField(blank=True, null=True, verbose_name=_('default course price'), help_text=_('set a default price. you can change it in the menu and event settings'))
    tags = TaggableManager(through=Tag, blank=True, verbose_name=_("#Hashtags"), help_text=_("List of hashtags, seperated by commas or spaces"))
    created_at = models.DateTimeField(auto_now_add=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, blank=True)

    public = models.BooleanField(default=False, verbose_name=_('public item'), help_text=_('make your course available for public or not'))
    active = models.BooleanField(default=True, blank=True)
    deleted = models.BooleanField(default=False, blank=True)

    __translatable_fields__ = ['name', 'slug', 'description']

    objects = CourseManager()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                # a creator can only have one variation of a course
                fields=['name', 'creator'],
                name='unique_dish_per_creator'
            ),
            models.UniqueConstraint(
                # only one dish/course with the same name can be public.
                fields=['name', 'public'],
                condition=Q(public=1),
                name='unique_public__dish'
            )
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("course-detail", args=[self.slug, str(self.id)])

    @classmethod
    def generate_unique_slug(cls, instance, name_val, slug_field_name):
        base_slug = slugify(name_val)
        unique_slug = base_slug
        suffix = 1
        ModelClass = instance.__class__

        # Checking slug uniqueness
        while cls.objects.filter(**{slug_field_name: unique_slug}).exclude(pk=instance.pk).exists():
            unique_slug = f"{base_slug}-{suffix}"
            suffix += 1

        return unique_slug

    def clean(self):
        super().clean()
        if not self.name:
            raise ValidationError({'name': 'Name is required.'})
        if self.price is None or self.price < 0:
            raise ValidationError({'price': 'Price must be non-negative'})

    def save(self, *args, **kwargs):
        # Ensure at least one translated name exists
        if not any(getattr(self, f"name_{lang_code[:2]}", None) for lang_code, _ in settings.LANGUAGES):
            raise ValueError("At least one translated name field must be set.")

        for lang_code, _ in settings.LANGUAGES:
            name_field = f"name_{lang_code[:2]}"
            slug_field = f"slug_{lang_code[:2]}"
            name_val = getattr(self, name_field, None)
            if name_val:
                unique_slug = self.generate_unique_slug(self, name_val, slug_field)
                setattr(self, slug_field, unique_slug)

        try:
            super().save(*args, **kwargs)
        except IntegrityError as e:
            raise ValidationError(
                {'name': ['This name is already in use. Please choose a different one.']}
            )

class CoursePicture(ImageEditing, UUIDBaseModel):
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    header_image = models.BooleanField(default=False)
    alt_text = models.CharField(max_length=255, blank=True, default="")

    # Profile Pictures
    pic_orig = models.ImageField(upload_to=PathAndRename(IMG_UPLOAD_PATH, 'orig'),
                                 default='img/course/default.jpg',
                                 verbose_name=_('course picture original'))

    # Legacy resized field kept for backward compatibility
    pic_resized = models.ImageField(upload_to=PathAndRename(IMG_UPLOAD_PATH, 'resized'),
                                    default='img/course/default.jpg',
                                    verbose_name=_('course picture resized'),
                                    null=True,
                                    blank=True)

    # New dedicated crops
    pic_1x1 = models.ImageField(upload_to=PathAndRename(IMG_UPLOAD_PATH, '1x1'),
                                 default='img/course/default.jpg',
                                 verbose_name=_('course picture 1x1'),
                                 blank=True,
                                 null=True)

    pic_4x3 = models.ImageField(upload_to=PathAndRename(IMG_UPLOAD_PATH, '4x3'),
                                 default='img/course/default.jpg',
                                 verbose_name=_('course picture 4x3'),
                                 blank=True,
                                 null=True)

    pic_16x9 = models.ImageField(upload_to=PathAndRename(IMG_UPLOAD_PATH, '16x9'),
                                  default='img/course/default.jpg',
                                  verbose_name=_('course picture 16x9'),
                                  blank=True,
                                  null=True)

    objects = CoursePictureManager()

    __pic_orig = None

    class Meta:
        constraints = [
            # Enforce uniqueness only for header images per course
            models.UniqueConstraint(
                fields=['course', 'header_image'],
                condition=Q(header_image=True),
                name='unique_header_image_per_course',
            )
        ]
        verbose_name = _('course picture')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__pic_orig = self.pic_orig

    def __str__(self):
        return f'{self.course.name}_{self.id}'
