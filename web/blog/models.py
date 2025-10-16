from django.db import models
from django.conf import settings
from django.utils.html import strip_tags
from django.utils.translation import gettext_lazy as _
from django.urls import reverse
from main.src.mixins.i18n_auto_detect_lang_and_set_slug import AutoLanguageAndSlugMixin
from meta.models import ModelMeta # django-meta package (SEO metadata)
import html
import json
import logging

from blog.managers.blog import BlogPostManager
from ckeditor_uploader import fields as ckeditor_models
from main.models import UUIDBaseModel
from taggit.managers import TaggableManager
from taggit.models import GenericUUIDTaggedItemBase, TaggedItemBase

# import custom functions
from main.src.mixins.image_editing import ImageEditing, PathAndRename

# Import static variables
PIC_FORMATS = settings.PIC_FORMATS
IMAGE_UPLOAD_PATH = 'img/blog/'
logger = logging.getLogger(__name__)

STATUS = (
    (0, _("draft")),
    (1, _("publish"))
)


class Tag(GenericUUIDTaggedItemBase, TaggedItemBase):

    class Meta:
        verbose_name = _("tag")
        verbose_name_plural = _("tags")


class BlogPost(AutoLanguageAndSlugMixin, ModelMeta, UUIDBaseModel):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='blog_posts')
    title = models.CharField(max_length=200,
                             unique=True,
                             help_text=_('a good title decides, if your post is being opened'),
                             error_messages={'null': _('title is required'),
                                             'unique': _('a blog post should have a unique title. Rename please!')})
    subtitle = models.CharField(max_length=255, blank=True)
    header_image_orig = models.ImageField(null=True, blank=True, upload_to=PathAndRename(IMAGE_UPLOAD_PATH, 'orig'))
    header_image_resized = models.ImageField(null=True, blank=True, upload_to=PathAndRename(IMAGE_UPLOAD_PATH, 'resized'))
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    content = ckeditor_models.RichTextUploadingField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(blank=True, null=True)
    status = models.SmallIntegerField(choices=STATUS, default=0)
    meta_description = models.TextField(max_length=200, blank=True)
    tags = TaggableManager(through=Tag, blank=True, verbose_name=_("#Hashtags"), help_text=_("List of hashtags, seperated by commas or spaces"))
    language = models.CharField(blank=True, max_length=2, choices=settings.LANGUAGES, default='')

    _metadata = {
        'title': 'title',
        'author': 'author',
        'image': 'get_header_image_url',
        'updated_at': 'updated_at',
        'description': 'meta_description',
        'keywords': 'get_keywords',
        'json_ld': 'get_structured_data',
    }

    # i18n: define translatable fields
    __translatable_fields__ = ['title', 'subtitle', 'slug', 'content', 'meta_description']

    # i18n: Define attributes for 'AutoLanguageAndSlugMixin'
    fields_for_language = ['content', 'title', 'subtitle']
    name_field = 'title'
    translatable_fields = __translatable_fields__

    objects = BlogPostManager()

    class Meta:
        ordering = ['-created_at']
        verbose_name = _('blog post')

    def __str__(self):
        return self.title

    def get_structured_data(self):
        """
        returns a JSON-LD object for SEO
        """

        sd = {
            "@context": "https://schema.org/",
            "@type": "blogPosting",
            "headline": self.title,
            "author": {
                "@type": "Person",
                "name": self.author.first_name,
            },
            "image": self.get_header_image_url(),
            "dateModified": self.updated_at.isoformat(),
            "description": html.escape(self.meta_description),
            "articleBody": html.escape(self.content),
            "readingTime": f"{len(strip_tags(self.content).split()) // 200} Minutes",
            "publisher": {
                "@type": "Organization",
                "name": "Food Nomad",
            },
            "mainEntityOfPage": {
                "@type": "WebPage",
                "@id": self.get_absolute_url(),
            },
            "keywords": self.get_keywords(),
            "articleSection": "Blog",
            "inLanguage": self.language,
        }

        logo = {"logo": {
            "@type": "ImageObject",
            "url": "https://example.com/logo.png",}}

        # sd.get("publisher").update(logo) # todo: edit logo and uncomment and add logo, as soon as available

        return json.dumps(sd)

    def get_keywords(self):
        """
        returns keywords/tags
        """
        return [tag.name for tag in self.tags.all()]

    def get_absolute_url(self):
        return reverse("blog-post-detail", args=[self.slug, str(self.id)])

    def get_header_image_url(self):
        # Ensure this method returns the correct URL format
        if self.header_image_resized:
            logger.debug(f"'get_header_image_url function -> {self.header_image_resized.url}")
            return self.header_image_resized.url
        else:
            return None


class BlogPicture(ImageEditing, UUIDBaseModel):
    """
    pictures in blog.
    """
    blog_post = models.ForeignKey(BlogPost, on_delete=models.CASCADE)
    alt_text = models.CharField(max_length=255, blank=True, default="")
    pic_orig = models.ImageField(upload_to=PathAndRename(IMAGE_UPLOAD_PATH, 'orig'),
                                 verbose_name=_('content picture'),
                                 help_text=_('upload pictures for your blog post'),
                                 null=False)

    pic_1920 = models.ImageField(upload_to=PathAndRename(IMAGE_UPLOAD_PATH, '1920'),
                                 null=True)

    __pic_orig = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__pic_orig = self.pic_orig

    def __str__(self):
        return f"{self.pic_orig}"

    def save(self, *args, **kwargs):
        """
        If the instance already has been saved, it has an id, and we set force_update to True
        """
        if self.id:
            force_update = True
        else:
            force_update = False

        if self.pic_orig != self.__pic_orig:
            # Original image has changed - create thumbnail
            if not self.make_thumbnail(formats=[(1920, 1080)], orig_pic_fieldname='pic_orig'):
                # set to a default thumbnail
                raise Exception('Could not create thumbnail - is the file type valid?')

        # Force an UPDATE SQL query if we're editing the image to avoid integrity exception
        super(BlogPicture, self).save(force_update=force_update, *args, **kwargs)
        self.__pic_orig = self.pic_orig
