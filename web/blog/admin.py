import blog.translation # needed for TranslationAdmin to work

from django.contrib import admin
from blog.models import BlogPost, BlogPicture
from modeltranslation.admin import TranslationAdmin


@admin.register(BlogPicture)
class BlogPictureAdmin(admin.ModelAdmin):
    model = BlogPicture


@admin.register(BlogPost)
class BlogPostAdmin(TranslationAdmin):
    model = BlogPost

    list_display = (
        "id",
        "title",
        "subtitle",
        "slug",
        "published_at",
        "status",
    )
    list_filter = (
        "status",
        "published_at",
    )
    list_editable = (
        "title",
        "subtitle",
        "slug",
        "published_at",
        "status",
    )
    search_fields = (
        "title",
        "subtitle",
        "slug",
        "content",
    )
    prepopulated_fields = {
        "slug": (
            "title",
            "subtitle",
        )
    }
    date_hierarchy = "published_at"
    save_on_top = True
