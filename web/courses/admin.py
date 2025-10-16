from django.contrib import admin

from courses.models import CourseType, CoursePicture, Course, Tag

from courses.forms import CoursePictureForm


class CourseTypeAdmin(admin.ModelAdmin):
    list_display = ('course_type',)


class CourseAdmin(admin.ModelAdmin):
    list_display = ('name',)


class TagAdmin(admin.ModelAdmin):
    list_display = ('tag',)


class CoursePicturesAdmin(admin.ModelAdmin):
    form = CoursePictureForm
    list_display = ('pic_orig',)


admin.site.register(CourseType, CourseTypeAdmin)
admin.site.register(CoursePicture)
admin.site.register(Course, CourseAdmin)
admin.site.register(Tag, TagAdmin)
