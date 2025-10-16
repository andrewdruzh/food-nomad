'''
file: blog/managers/blog.py
'''

from django.db import models
from django.core.exceptions import ObjectDoesNotExist


class BlogPostQuerySet(models.QuerySet):
    def get_blog_post_by_id(self, blog_post_id):
        try:
            return self.get(id=blog_post_id)
        except ObjectDoesNotExist:
            return None

    def filter_published_blog_posts(self):
        return self.filter(status=1)

    def filter_similar_blog_posts(self, blog_post_id):
        # todo: optimize as this only returns the newest posts

        return self.filter_published_blog_posts().exclude(id=blog_post_id).order_by('-published_at')[:3]


class BlogPostManager(models.Manager):
    def get_queryset(self):
        return BlogPostQuerySet(self.model, using=self._db)

    def get_blog_post_by_id(self, blog_post_id):
        return self.get_queryset().get_blog_post_by_id(blog_post_id=blog_post_id)

    def filter_published_blog_posts(self):
        return self.get_queryset().filter_published_blog_posts()

    def filter_similar_blog_posts(self, blog_post_id):
        return self.get_queryset().filter_similar_blog_posts(blog_post_id=blog_post_id)
