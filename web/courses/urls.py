from django.urls import path
from courses import views


urlpatterns = [
    path('course/', views.list_courses, name='list-courses'),
    path('course/wizard/create/', views.course_wizard, name='create-course-wizard'),
    path('course/wizard/update/<uuid:pk>', views.course_wizard, name='update-course-wizard'),
    path('course/create/', views.create_course, name='create-course'),
    path('course/update/<uuid:pk>/', views.update_course, name='update-course'),
    path('course/delete/<uuid:pk>/', views.delete_course, name='delete-course'),
    path('course/detail/<slug:slug>/<uuid:pk>/', views.course_detail, name='course-detail'),
]

# htmx url patterns
urlpatterns += [
    path('course/picture/upload/<str:course_id>/', views.upload_course_picture, name='upload-course-picture'),
    path('course/picture/upload/partial/<str:course_id>/', views.upload_course_picture_partial, name='upload-course-picture-partial'),
    #path('course/create/default_course_info/<uuid:pk>', views.get_default_course_info, name='default-course-info'), # todo: delete if obsolete (incl. view)
]
