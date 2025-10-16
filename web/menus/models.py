"""
file: menus/models.py
Database tables for menu
"""

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

# import helper functions
from main.src.mixins.image_editing import ImageEditing
from main.src.mixins.image_editing import PathAndRename
from main.src.mixins.i18n_auto_detect_lang_and_set_slug import AutoLanguageAndSlugMixin
from main.i18n.utils import get_language_from_text

# import models
from courses.models import Course
from main.models import UUIDBaseModel
from taggit.models import GenericUUIDTaggedItemBase, TaggedItemBase
from rating_system.models import AverageRating

# import managers
from menus.managers.menu import MenuManager
from menus.managers.menu_item import MenuItemManager
from taggit.managers import TaggableManager

import logging


logger = logging.getLogger(__name__)

PIC_FORMATS = settings.PIC_FORMATS
IMG_UPLOAD_PATH = 'img/menu/'


class MenuTag(GenericUUIDTaggedItemBase, TaggedItemBase):

    class Meta:
        verbose_name = _("menu tag")
        verbose_name_plural = _("menu tags")


class MenuItemTag(GenericUUIDTaggedItemBase, TaggedItemBase):

    class Meta:
        verbose_name = _("menu item tag")
        verbose_name_plural = _("menu item tags")


class Menu(AutoLanguageAndSlugMixin, UUIDBaseModel):
    # assemble a menu from different courses --> "Movie"
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, related_name='creator_id_menu', on_delete=models.PROTECT)

    name = models.CharField(max_length=100, default='', verbose_name=_('menu name'), help_text=_('i.e. saturday night fajita night'))
    slug = models.SlugField(max_length=255, blank=True)
    description = models.TextField(max_length=500, default='', verbose_name=_('menu description'), help_text=_('describe the menu.'))
    language = models.CharField(max_length=2, choices=settings.LANGUAGES, default='en')
    tags = TaggableManager(through=MenuTag, blank=True, verbose_name=_("#Hashtags"), help_text=_("List of hashtags, seperated by commas or spaces"))
    duration_minutes = models.IntegerField(default=30, blank=True, null=True)

    menu_item = models.ManyToManyField(Course, through='MenuItem', blank=True)

    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('creation date'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Updated at')

    public = models.BooleanField(default=False, verbose_name=_('public menu'), help_text=_('if set to public, other useres can add your menu to their events'))

    __translatable_fields__ = ['name', 'slug', 'description']

    objects = MenuManager()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['slug', 'creator'], name='unique_slug_per_creator'),
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("menu-detail", args=[self.slug, self.id, False])

    @property
    def get_average_rating(self):

        avg_ratings = AverageRating.objects.filter(
            content_type=ContentType.objects.get_for_model(self),
            object_id=self.pk
        )

        logger.debug(f"Menu.get_average_rating: {avg_ratings}")

        return avg_ratings


class MenuPicture(ImageEditing, UUIDBaseModel):
    # Table to store courses' pictures
    menu = models.ForeignKey(Menu, on_delete=models.CASCADE)
    header_image = models.BooleanField(default=False)
    alt_text = models.CharField(max_length=255, blank=True, default="")

    pic_orig = models.ImageField(upload_to=PathAndRename(IMG_UPLOAD_PATH, 'orig'),
                                 default='img/menu/default.jpg',
                                 verbose_name=_('menu picture original'),
                                 blank=True)

    # Legacy resized field kept for backward compatibility
    pic_resized = models.ImageField(upload_to=PathAndRename(IMG_UPLOAD_PATH, 'resized'),
                                    default='img/menu/default.jpg',
                                    verbose_name=_('menu picture resized'),
                                    blank=True,
                                    null=True)

    # New dedicated crops
    pic_1x1 = models.ImageField(upload_to=PathAndRename(IMG_UPLOAD_PATH, '1x1'),
                                 default='img/menu/default.jpg',
                                 verbose_name=_('menu picture 1x1'),
                                 blank=True,
                                 null=True)

    pic_4x3 = models.ImageField(upload_to=PathAndRename(IMG_UPLOAD_PATH, '4x3'),
                                 default='img/menu/default.jpg',
                                 verbose_name=_('menu picture 4x3'),
                                 blank=True,
                                 null=True)

    pic_16x9 = models.ImageField(upload_to=PathAndRename(IMG_UPLOAD_PATH, '16x9'),
                                  default='img/menu/default.jpg',
                                  verbose_name=_('menu picture 16x9'),
                                  blank=True,
                                  null=True)

    def __str__(self):
        try:
            if self.menu and hasattr(self.menu, 'creator') and self.menu.creator:
                return f"{self.menu.creator}_{self.menu.name}"
            elif self.menu:
                return f"MenuPicture_for_{self.menu.name or 'unnamed_menu'}"
            else:
                return f"MenuPicture_{self.pk or 'new'}"
        except Exception:
            return f"MenuPicture_{self.pk or 'new'}"


class MenuItem(UUIDBaseModel):

    class CourseType(models.TextChoices):

        APPETIZER = '10', _('appetizer')
        STARTER = '20', _('starter')
        MAIN = '30', _('main course')
        DESSERT = '40', _('dessert')

        SOUP = '21', _('soup')
        SALAD = '22', _('salad')

        PRIMO = '31', _('primo')
        PASTA = '32', _('pasta')

        SECONDO = '33', _('secondo')
        FISH = '34',  _('fish')
        MEAT = '35', _('meat')

        PIZZA = '36', _('pizza')
        HAMBURGER = '37', _('hamburger')

        CHEESE = '41', _('cheese')
        FRUITS = '42', _('fruits')
        CAKES = '43', _('cakes')
        ICE_CREAM = '44', _('ice cream')
        DIGESTIVE = '45', _('digestive')

    menu = models.ForeignKey(Menu, on_delete=models.CASCADE, verbose_name=_('menu name'), related_name='menuitem')
    course = models.ForeignKey(Course, on_delete=models.SET_NULL, verbose_name=_('course name'), null=True, blank=True)
    course_type = models.CharField(choices=CourseType.choices, max_length=3, verbose_name=_('course type'))
    description = models.TextField(max_length=500, default="", help_text=_("when selecting a course, the referring description is suggested. You can override it here, the original description of the dish remains unchanged."), null=True, blank=True)
    tags = TaggableManager(through=MenuItemTag, blank=True, verbose_name=_("#Hashtags"), help_text=_("List of hashtags, seperated by commas or spaces"))
    course_position = models.PositiveSmallIntegerField(verbose_name=_('course position'))
    price = models.IntegerField(blank=True, null=True, help_text=_('take the default price or override to your needs'), verbose_name=_('course price'))
    language = models.CharField(blank=True, max_length=2, choices=settings.LANGUAGES, default='en')

    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    __translatable_fields__ = ['description']

    objects = MenuItemManager()

    def __str__(self):
        return f'{self.menu.name}_{self.course_type}_{self.course.name}'

    class Meta:

        constraints = [
            models.UniqueConstraint(
                fields=['menu', 'course_position'],
                name='unique_position_per_menu'
            ),
            models.UniqueConstraint(
                fields=['menu', 'course'],
                name='unique_course_per_menu'
            ),
        ]

        ordering = ['menu', 'course_position']
