"""
file: courses/forms.py
"""
from django import forms
from django.utils.translation import gettext_lazy as _
from django.forms import modelformset_factory
from main.src.mixins.image_editing import ImageEditing
from main.forms import BaseGenericNestedFormset
from main.src.image_processing.image_cropping import CroppableImageFormMixin

# Import models
from courses.models import Course, CourseType, CoursePicture
from menus.models import MenuItem
import logging


logger = logging.getLogger(__name__)


"""
Course Forms
"""
class CourseTypeForm(forms.ModelForm):

    class Meta:
        model = CourseType
        fields = ('course_type',)


class CourseForm(forms.ModelForm):
    type = forms.ChoiceField(choices=MenuItem.CourseType.choices, required=False)

    class Meta:
        model = Course
        #template_name = 'courses/partials/course_form.html'
        fields = '__all__'
        exclude = ('language',)

    def add_errors_from_dict(self, errors):
        for field, error_messages in errors.items():
            for error_message in error_messages:
                self.add_error(field, error_message)


CourseFormset = modelformset_factory(
    model=Course,
    form=CourseForm,
    extra=1,
    can_delete=True,
    can_order=True,
)


"""
CoursePicture Forms
"""
class CoursePictureForm(CroppableImageFormMixin, forms.ModelForm, ImageEditing):

    class Meta:
        model = CoursePicture
        fields = ('pic_orig', 'pic_1x1', 'pic_4x3', 'pic_16x9', 'course', )
        exclude = ('pic_1x1', 'pic_4x3', 'pic_16x9', 'course', )
        widgets = {
            'pic_orig': forms.FileInput,
        }
        # used for CroppableImageFormMixin
        crop_fk_field = 'course'
        crop_related_model = CoursePicture
        crop_related_field = 'course'
        crop_image_config = {
            'orig': 'pic_orig',
            'resized': 'pic_1x1',
            'dimension': (1080, 1080),
            'auto_aspect_crops': {
                (4, 3): 'pic_4x3',
                (16, 9): 'pic_16x9',
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        course_instance = getattr(self.instance, 'course', None)

        if course_instance and course_instance.pk and not self.instance.pk:
            # Assuming 'course_instance' is an instance of Course or related model
            # Fetch the 'CoursePicture' related to this course instance, if it exists
            try:
                course_picture = CoursePicture.objects.get(course=course_instance.id)
                # prefill fields if available
                if 'pic_1x1' in self.fields:
                    self.fields['pic_1x1'].initial = getattr(course_picture, 'pic_1x1', None)
                self.fields['pic_orig'].initial = course_picture.pic_orig
            except CoursePicture.DoesNotExist:
                pass  # No CoursePicture found for this course instance
        else:
            # If the form is in create mode, you may set initial values based on your requirements
            pass

    def save(self, commit=True):
        return super().save(commit=commit)

    def clean_pic_orig(self):
        pic = self.cleaned_data.get('pic_orig')
        if not pic:
            return pic
        # Server-side validations aligned with MenuPictureForm
        max_bytes = 5 * 1024 * 1024  # 5 MB
        allowed_mimetypes = {"image/jpeg", "image/png", "image/webp", "image/gif"}
        name = getattr(pic, 'name', '')
        content_type = getattr(pic, 'content_type', '')
        ext = (name.rsplit('.', 1)[-1].lower() if '.' in name else '')
        allowed_ext = {"jpg", "jpeg", "png", "webp", "gif"}

        if (content_type not in allowed_mimetypes) and (ext not in allowed_ext):
            raise forms.ValidationError(_("Unsupported file format. Allowed: JPG, PNG, WEBP, GIF."))
        if getattr(pic, 'size', 0) and pic.size > max_bytes:
            raise forms.ValidationError(_("File is too large. Maximum size is 5 MB."))
        return pic


CoursePictureFormset = modelformset_factory(
    CoursePicture,
    form=CoursePictureForm,
    extra=1,
    can_delete=False,
    can_order=False,
)


class NestedCourseFormset(BaseGenericNestedFormset):
    """
    Nesting CoursePictureFormset into CourseFormset
    todo: check if needed.. might be obsolete
    """
    parent_model = Course
    form = CourseForm
    extra = 1
    can_delete = True
    can_order = True
    min_num = 0
    max_num = 13

    def __init__(self, *args, **kwargs):
        # Pass the specific nested formset class for this instance
        kwargs['nested_formset_class'] = CoursePictureFormset
        super().__init__(*args, **kwargs)
