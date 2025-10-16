from django.urls import path
from blog import views

urlpatterns = [
    path('blog/manage', views.manage_blog_posts, name='manage-blog-posts'),
    path('blog/list/<str:status>', views.list_blog_posts, name='list-blog-posts'),
    path('blog/create', views.create_blog_post, name='create-blog-post'),
    path('blog/create/hx-upload-blog-header-image/<str:pk>', views.hx_upload_blog_header_image, name='hx-blog-upload-header-image'),
    path('blog/update/<uuid:pk>', views.update_blog_post, name='update-blog-post'),
    path('blog/delete/<uuid:pk>', views.delete_blog_post, name='delete-blog-post'),
    path('blog/detail/<slug:slug>/<uuid:pk>', views.blog_post_detail, name="blog-post-detail"),
    path('blog/detail/<uuid:pk>/<slug:slug>', views.blog_post_detail, name="blog-post-detail-2"),
]
