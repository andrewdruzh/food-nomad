from django.shortcuts import render, HttpResponse, HttpResponsePermanentRedirect, HttpResponseRedirect, reverse
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext_lazy as _
import logging

import datetime
import json

from blog.models import BlogPost
from blog.forms import BlogPostForm
from django.core.exceptions import PermissionDenied
from main.models.user_activity import UserActivity


logger = logging.getLogger(__name__)


@login_required(login_url='login')
def create_blog_post(request):
    user = get_user_model()
    current_user = user.objects.get(id=request.user.id)

    action = 'POST'
    blog_post_form = BlogPostForm(request.POST or None,
                                  request.FILES or None,
                                  initial={'author': current_user},
                                  )
    if request.POST:
        if all([blog_post_form.is_valid()]):
            blog_post = blog_post_form.save(commit=False)
            if not blog_post.author:
                blog_post.author = current_user

            if 'status' in blog_post_form.changed_data:
                if blog_post.status == 1:  # 1 -> 'publish'
                    blog_post.published_at = datetime.datetime.now()
                elif blog_post.status == 0:  # 0 -> 'draft'
                    blog_post.published_at = None

            # commit the save
            blog_post.save()
            # save m2m fields (hashtags)
            blog_post_form.save_m2m()

            blog_post_form = BlogPostForm(instance=blog_post)

            context = {
                'blog_post_form': blog_post_form,
            }

            return HttpResponseRedirect(
                reverse('update-blog-post', args=[blog_post.id]),
                status=302,  # 204 -> no redirect; 302 -> redirect
                headers={
                    'hx-trigger': json.dumps(
                        {"blogPostDeleted": None,
                         "showMessage": f"Blog Post {blog_post.title} successfully created."}
                    )}
            )

        else:
            logger.warning(f"blog form not valid: {blog_post_form.errors}")

    context = {
        'title': _("create blog post"),
        'action': action,
        'blog_post_form': blog_post_form,
    }

    return render(request, 'blog/create_blog_post.html', context)


@login_required(login_url='login')
def update_blog_post(request, pk):
    # todo: blog post author is buggy...
    action = 'UPDATE'
    blog_post_instance = BlogPost.objects.get(id=pk)
    blog_post_form = BlogPostForm(request.POST or None,
                                  request.FILES or None,
                                  instance=blog_post_instance)

    logger.debug(f"leading language: {blog_post_instance.language}")

    if request.POST:
        if blog_post_form.is_valid():
            user = get_user_model()
            current_user = user.objects.get(id=request.user.id)

            blog_post = blog_post_form.save(commit=False)

            if not blog_post.author:
                blog_post.author = current_user

            if 'status' in blog_post_form.changed_data:
                if blog_post.status == 1:  # 1 -> 'publish'
                    blog_post.published_at = datetime.datetime.now()
                elif blog_post.status == 0:  # 0 -> 'draft'
                    blog_post.published_at = None
            # commit the save
            blog_post.save()
            # save m2m fields (hashtags)
            blog_post_form.save_m2m()

        else:
            logger.warning(f"blog form not valid: {blog_post_form.errors}")

    context = {
        'blog_post_form': blog_post_form,
        'action': action
    }

    return render(request, 'blog/create_blog_post.html', context)


def list_blog_posts(request, status="all"):
    if status == "published":
        blog_posts = BlogPost.objects.filter(status=1)
    elif status == "draft":
        blog_posts = BlogPost.objects.filter(status=0)
    else:
        blog_posts = BlogPost.objects.all()

    context = {
        'blog_posts': blog_posts,
    }

    return render(request, 'blog/partials/list_blog_posts.html', context)


@login_required(login_url='login')
def manage_blog_posts(request):

    blog_posts = BlogPost.objects.all()

    if request.htmx:
        template = 'blog/partials/_manage_blog_posts.html'
    else:
        template = 'blog/manage_blog_posts.html'

    context = {
        'blog_posts': blog_posts,
    }

    return render(request, template, context)


@login_required(login_url='login')
def delete_blog_post(request, pk):
    item = BlogPost.objects.get(id=pk)

    context = {'item': item}

    if request.method == 'DELETE':
        item.delete()

        return HttpResponse(
            status=204,
            headers={
                'hx-trigger': json.dumps(
                    {"blogPostDeleted": None,
                     "showMessage": f"Blog Post {item.title} successfully deleted."}
                )}
        )

    return render(request, 'main/components/delete_form.html', context)


def blog_post_detail(request, pk, slug):
    blog_post = get_object_or_404(BlogPost, id=pk)

    if slug == blog_post.slug:
        similar_posts = BlogPost.objects.filter_similar_blog_posts(blog_post_id=pk)

        context = {
            'blog_post': blog_post,
            'other_blog_posts': similar_posts,
            'title': blog_post.title,
            'meta': blog_post.as_meta(),
        }

        UserActivity.objects.save_user_activity(request=request, obj=blog_post)

        return render(request, 'blog/blog_post_detail.html', context)
    else:
        return HttpResponsePermanentRedirect(blog_post.get_absolute_url())


@login_required(login_url='login')
def hx_upload_blog_header_image(request, pk=None):
    action = 'POST'

    if pk:
        blog_post_instance = BlogPost.objects.get_blog_post_by_id(blog_post_id=pk)

    blog_post_form = BlogPostForm(request.POST or None,
                                  request.FILES or None,
                                  instance=blog_post_instance,
                                  initial={'author': request.user},
                                  )

    context = {
        'action': action,
        'blog_post_form': blog_post_form,
    }

    if request.POST:
        # todo: this view should probably not handle post requests, but get requests only
        raise PermissionDenied()

    return render(request, 'blog/partials/blog_post_upload_header_image_modal_cropper.html', context)
