'''
file: /courses/views.py
'''
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.files.storage import FileSystemStorage
from django.db import IntegrityError
from django.shortcuts import render, HttpResponse, get_object_or_404
from django.utils import translation
from django.utils.translation import gettext_lazy as _
import json
import uuid
import os

from courses.forms import CourseForm, CoursePictureForm
from courses.models import Course, CoursePicture

from formtools.wizard.views import SessionWizardView
import logging

logger = logging.getLogger(__name__)

def list_courses(request):
    courses = Course.objects.filter_by_creator(creator=request.user)

    context = {
        "courses": courses,
        "show_edit_button": True,
    }

    return render(request, 'courses/list_courses.html', context)


@login_required(login_url='login')
def course_wizard(request, pk=None):
    if pk:
        course = Course.objects.get_by_id(course_id=pk)
        original_language = course.language
        course_picture = CoursePicture.objects.filter_by_course(course=course).first()
    else:
        course = None
        course_picture = None
        original_language = None

    is_success = True

    if original_language:
        with translation.override(original_language):
            course_form = CourseForm(request.POST or None, instance=course)
            course_picture_form = CoursePictureForm(request.POST or None, request.FILES or None, instance=course_picture)
    else:
        course_form = CourseForm(request.POST or None, instance=course)
        course_picture_form = CoursePictureForm(request.POST or None, request.FILES or None, instance=course_picture)

    if "update" in request.path_info:
        modal_title = _("update course")
    elif "create" in request.path_info:
        modal_title = _("create course")

    modal_save_button_classes = ""
    modal_form_url = "courses/partials/wizard_course_update.html"
    modal_size = "modal-content-xl"

    if request.POST:
        if course_form.is_valid() and course_form.cleaned_data.get('name', None) not in ['', None,
                                                                                         "None"] and course_form.has_changed():
            logger.info(f"course_form is valid and has changed {course_form.cleaned_data}")
            try:
                updated_course = course_form.save(commit=False)
                updated_course.creator = request.user  # todo: only set creator, if it was not set already
                course_form.save_m2m()
                updated_course.save()
            except ValueError as err:
                logger.error(f"ValueError occured: {err}")
                course_form.add_error('name', _('This name is already in use. Please choose a different one.'))
                is_success = False
        else:
            logger.info(f"course_form not valid {course_form.errors}")

        if course_picture_form.is_valid() and course_picture_form.cleaned_data.get('x', None) is not None:
            course_picture = course_picture_form.save(course=course)
            updated_course = course
        else:
            logger.debug(f"picture form not valid {course_picture_form.cleaned_data}, {course_picture_form.errors}, {course_picture_form.non_field_errors}")

        if is_success:
            return HttpResponse(
                status=204,
                headers={
                    'hx-trigger': json.dumps({
                        "courseChanged": None,
                        "showMessage": f"Course '{updated_course.name}' was successfully {'updated' if pk else 'added'}."
                    })
                })

    context = {
        "course": course,
        "course_form": course_form,
        "course_picture_form": course_picture_form,
    }

    modal_context = {
        'modal_title': modal_title,
        'modal_form_url': modal_form_url,
        'modal_size': modal_size,
        'modal_footer_save_button_submit': False,
        "modal_footer_button_close": True,
        "modal_footer_button_close_and_save": True,  # close and fire js event
        "modal_footer_button_edit": False,
        "modal_script": [],
        "modal_formprefix": course_form.prefix,
        "modal_save_button_classes": modal_save_button_classes,
        "target_edit": "#modal-placeholder-xl",
        "request_path": f"",  # absolute url, reverse not working (I think)
    }

    context.update(modal_context)

    return render(request, "main/components/modal.html", context)


@login_required(login_url='login')
def create_course_wizard(request):
    course_form = CourseForm(request.POST or None)
    course_picture_form = CoursePictureForm(request.FILES or None)

    if "update" in request.path_info:
        modal_title = _("update course")
    elif "create" in request.path_info:
        modal_title = _("create course")

    modal_save_button_classes = ""
    modal_form_url = "courses/partials/wizard_course_update.html"
    modal_size = "modal-content-xl"

    if request.POST:
        if course_form.is_valid():
            course = course_form.save(commit=False)
            course.creator = request.user  # todo: only set creator, if it was not set already
            course_form.save_m2m()
            course.save()
        else:
            logger.debug(f"Course_form not valid: {course_form.errors}")

        if course_picture_form.is_valid():
            course_image_data = course_picture_form.cleaned_data
            course_image_data.remove("pic_orig")

            # save course
            course_picture = course_picture_form.save(course)
            logger.debug("success 1!")
            # create a form Instance (makes cropping and saving easier)
        else:
            logger.debug(f"Course_picture_form not valid: {course_picture_form.errors}")

        logger.debug("course saved and done!")
        return HttpResponse(
            status=204,
            headers={
                'closeModal': 'false',
                'hx-trigger': json.dumps({
                    "courseChanged": None,
                    "showMessage": f"Course '{course.name}' was successfully added."
                })
            })

    context = {
        "course_form": course_form,
    }

    modal_context = {
        'modal_title': modal_title,
        'modal_form_url': modal_form_url,
        'modal_size': modal_size,
        'modal_footer_save_button_submit': False,
        "modal_footer_button_close": True,
        "modal_footer_button_close_and_save": True,  # close and fire js event
        "modal_footer_button_edit": False,
        "modal_script": [],
        "modal_formprefix": course_form.prefix,
        "modal_save_button_classes": modal_save_button_classes,
        "target_edit": "#modal-placeholder-xl",
        "request_path": f"",  # absolute url, reverse not working (I think)
    }

    context.update(modal_context)

    return render(request, "main/components/modal.html", context)


@login_required(login_url='login')
def update_course_wizard(request, pk):
    course = Course.objects.get_by_id(course_id=pk)
    course_picture = CoursePicture.objects.filter_by_course(course=course).first()

    course_form = CourseForm(request.POST or None, instance=course,)
    course_picture_form = CoursePictureForm(request.POST or None, request.FILES or None, instance=course_picture)

    if "update" in request.path_info:
        modal_title = _("update course")
    elif "create" in request.path_info:
        modal_title = _("create course")

    modal_save_button_classes = ""
    modal_form_url = "courses/partials/wizard_course_update.html"
    modal_size = "modal-content-xl"

    if request.POST:

        if course_form.is_valid() and course_form.cleaned_data.get('name', None) not in ['', None, "None"] and course_form.has_changed():
            logger.debug(f"course_form is valid and has changed {course_form.cleaned_data}")
            updated_course = course_form.save(commit=False)
            updated_course.creator = request.user  # todo: only set creator, if it was not set already
            course_form.save_m2m()
            updated_course.save()
        else:
            logger.debug(f"course_form not valid {course_form.errors}")

        if course_picture_form.is_valid():
            # Check if we have crop coordinates (manual cropping)
            x = course_picture_form.cleaned_data.get('x')
            y = course_picture_form.cleaned_data.get('y')
            width = course_picture_form.cleaned_data.get('width')
            height = course_picture_form.cleaned_data.get('height')
            
            if x is not None and y is not None and width is not None and height is not None:
                logger.debug(f"Saving course picture with crop coordinates: x={x}, y={y}, width={width}, height={height}")
                course_picture = course_picture_form.save(course=course)
            else:
                logger.debug(f"Course picture form valid but no crop coordinates provided - skipping image processing")
        else:
            logger.debug(f"picture form not valid {course_picture_form.cleaned_data}, {course_picture_form.errors}, {course_picture_form.non_field_errors}")

        return HttpResponse(
            status=204,
            headers={
                'hx-trigger': json.dumps({
                    "courseChanged": None,
                    "showMessage": f"Course '{course.name}' was successfully updated."
                })
            })

    context = {
        "course": course,
        "course_form": course_form,
        "course_picture_form": course_picture_form,
    }

    modal_context = {
        'modal_title': modal_title,
        'modal_form_url': modal_form_url,
        'modal_size': modal_size,
        'modal_footer_save_button_submit': False,
        "modal_footer_button_close": True,
        "modal_footer_button_close_and_save": True,  # close and fire js event
        "modal_footer_button_edit": False,
        "modal_script": [],
        "modal_formprefix": course_form.prefix,
        "modal_save_button_classes": modal_save_button_classes,
        "target_edit": "#modal-placeholder-xl",
        "request_path": f"",  # absolute url, reverse not working (I think)
    }

    context.update(modal_context)

    return render(request, "main/components/modal.html", context)

FORMS = {
    "course_form": CourseForm,
    "course_picture_form": CoursePicture,
}


class CreateCourseWizard(SessionWizardView):
    """
    setup or update an event/dinner (i.e. dinner, brunch, ritual, ...)
    Combines existing menu, dining venue and add rule for dinner/events

    for new setting up new menus/dishes/venues, other views are required.
    """
    file_storage = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, 'img/dinner/wizard'))

    form_list = list(FORMS.items())
    template_name = "main/components/modal.html"

    instance_dict = {}

    completed_steps = set()

    def create_instance_dict(self, pk):
        """
        custom method to load form instances. Has to be method, in order to be able to call pk variable.
        """
        course = Course.objects.get_by_id(course_id=pk)

        instance_dict = {
            "course_form": course,
            "course_picture_form": CoursePicture.objects.filter_by_course(course=course).first(),
        }

        self.instance_dict = instance_dict

    def get_form_instance(self, step):
        pk = self.kwargs.get('pk')

        self.create_instance_dict(pk)

        return self.instance_dict.get(step, None)

    def get_context_data(self, form, **kwargs):
        """
        pass context variables to the template.
        completed_steps -> list of completed steps, used to make them available in the navbar
        step_titles -> titles for the navbar
        update -> if pk (dinner) is passed to the view, it is an update view
        dict_schedules -> dict_schedules is used to populate the form. it is not standard Django form.
        """
        context = super().get_context_data(form=form, **kwargs)

        # store completed steps in a variable to enable/disable nav-items
        self.completed_steps.add(self.storage.current_step)
        context['completed_steps'] = self.completed_steps

        # define if create or update view
        context['update'] = False
        if self.kwargs.get('pk'):
            # pk is passed, so dinner is updated
            context['update'] = True

    def done(self, form_list, **kwargs):
        logger.debug("done!")


@login_required(login_url='login')
def create_course(request):
    course_form = CourseForm(request.POST or None, initial={'creator': request.user})

    if request.POST:
        if course_form.is_valid():
            course = course_form.save(commit=False)
            course.creator = request.user
            try:
                course.save()
                course_form.save_m2m()

                return HttpResponse(
                    status=204,
                    headers={
                        'closeModal': 'false',
                        'hx-trigger': json.dumps({
                            "courseChanged": None,
                            "showMessage": f"Course '{course.name}' was successfully added."
                        })
                    })

            except IntegrityError as err:
                course_form.add_error('name', "Name already exists. Please, try another one.")

        else:
            logger.error(f"Error in Course Form (create-view): {course_form.errors}")
            context = {'course_form': course_form}
            return render(request, 'courses/partials/course_form.html', context)

    context = {
        'course_form': course_form,
        'title': _("create course")
    }

    return render(request, 'courses/partials/course_form.html', context)


@login_required(login_url='login')
def update_course(request, pk):
    action = 'UPDATE'
    course_instance = Course.objects.get_by_id(course_id=pk)

    course_form = CourseForm(request.POST or None,
                             instance=course_instance)

    if request.POST:

        if all([course_form.is_valid()]):
            course = course_form.save(commit=False)
            course.creator = request.user
            course.save()
            course_form.save_m2m()

            return HttpResponse(
                status=204,
                headers={
                    'closeModal': 'false',
                    'hx-trigger': json.dumps({
                        "courseChanged": None,
                        "showMessage": f"Course '{course.name}' was successfully added to database."
                    })
                })

        else:
            logger.error(f"Error in Course Form (update-view): {course_form.errors}")

    context = {
        'action': action,
        'course_form': course_form,
        'course': course_instance,
    }

    return render(request, "courses/partials/course_form.html", context)


def course_detail(request, pk, slug):
    course = Course.objects.get(pk=pk)

    context = {
        "course": course,
        "title": course.name
    }

    return render(request, "courses/partials/course_detail.html", context)


@login_required(login_url='login')
def delete_course(request, pk):
    """
    Delete Menu, but leave dishes alone!
    """

    action = 'DELETE'
    course = Course.objects.get(pk=pk)

    if request.method == 'DELETE':
        if any([course.creator == request.user,
                request.user.is_admin,
                request.user.is_superuser]):
            course.delete()
        else:
            raise PermissionDenied()

        return HttpResponse(
            status=204,
            headers={
                'hx-trigger': json.dumps({
                    "courseDeleted": None,
                    "showMessage": f"Course '{course.name}' was successfully deleted."
                })
            })

    context = {'item': course,
               'action': action}

    return render(request, 'main/components/delete_form.html', context)


def upload_course_picture_partial(request, course_id=None):
    """
    picture upload view used with a modal form.
    """
    try:
        # assert that str is a valid UUID
        course_id = uuid.UUID(course_id)

        course = Course.objects.get_by_id(course_id=course_id)
        course_pictures = CoursePicture.objects.filter_by_course(course=course_id)
    except ValueError:
        if course_id in [None, 'None']:
            course = Course.objects.none()
            course_pictures = CoursePicture.objects.none()
        else:
            raise ValueError("ValueError: 'menu_id' is not a valid UUID and not NoneType")

    form_url = "main/components/images/image_cropping_form.html"

    image_formset = CourseWithPicturesFormset(
        data=request.POST or None,
        files=request.FILES or None,
        queryset=course_pictures,
    )

    if request.POST:
        if all([image_formset.is_valid()]):
            for form in image_formset:
                if form.cleaned_data.get('DELETE'):
                    form.instance.delete()
                elif form.has_changed():
                    try:
                        image = form.save(course=course)
                    except Exception as err:
                        raise Exception(f"While trying to upload a course picture through 'upload_course_picture' view this error occurred: \nError Message: {err}, \nObject: {course}")
                else:
                    continue

            return HttpResponse(
                status=204,
                headers={
                    'closeModal': 'false',
                    'hx-trigger': json.dumps({
                        "courseChanged": None,
                        "showMessage": f"Image updated for '{course.name}'."
                    })
                })

        else:
            logger.debug(f"Image_Formset: {image_formset.errors}")

    context = {
        "course_pictures": course_pictures,
        "image_formset": image_formset,
    }

    return render(request, form_url, context)


@login_required(login_url='login')
def upload_course_picture(request, course_id=None):
    """
    picture upload view used with a modal form.
    """
    modal_title = _("upload & crop images")
    modal_size = 'modal-content-xl'
    modal_form_url = "main/components/images/image_cropping_form.html"
    modal_save_button_classes = 'copy-images-to-main-page'

    try:
        # assert that str is a valid UUID
        course_id = uuid.UUID(course_id)

        course = Course.objects.get_by_id(course_id=course_id)
        course_pictures = CoursePicture.objects.filter_by_course(course=course_id)
    except ValueError:
        if course_id in [None, 'None']:
            course = Course.objects.none()
            course_pictures = CoursePicture.objects.none()
        else:
            raise ValueError("ValueError: 'menu_id' is not a valid UUID and not NoneType")

    image_formset = CourseWithPicturesFormset(
        data=request.POST or None,
        files=request.FILES or None,
        queryset=course_pictures,
    )

    image_form = CoursePictureForm(data=request.POST or None,
                                   files=request.FILES or None)

    if request.POST:
        if all([image_formset.is_valid()]):
            for form in image_formset:
                if form.has_changed():
                    try:
                        image = form.save(course_instance=course)
                    except Exception as err:
                        raise Exception(f"While trying to upload a course picture through 'upload_course_picture' view this error occurred: \nError Message: {err}, \nObject: {course}")
                else:
                    continue

            return HttpResponse(
                status=204,
                headers={
                    'closeModal': 'false',
                    'hx-trigger': json.dumps({
                        "courseChanged": None,
                        "showMessage": f"Image updated for '{course.name}'."
                    })
                })

        else:
            logger.debug(f"Image_Formset: {image_formset.errors}")

    context = {
        "course_pictures": course_pictures,
        "image_formset": image_formset,
        "image_form": image_form,
    }

    modal_context = {
        'modal_title': modal_title,
        'modal_form_url': modal_form_url,
        'modal_size': modal_size,
        'modal_footer_save_button_submit': False,
        "modal_footer_button_close": True,
        "modal_footer_button_close_and_save": True,  # close and fire js event
        "modal_footer_button_edit": False,
        "modal_script": [],
        "modal_formprefix": image_formset.prefix,
        "modal_save_button_classes": modal_save_button_classes,
        "target_edit": "#modal-placeholder-xl",
        "request_path": f"",  # absolute url, reverse not working (I think)
    }

    context.update(modal_context)

    return render(request, 'main/components/modal.html', context)


@login_required(login_url='login')
def get_default_course_info(request, pk):
    # todo: test if obsolete. Delete url pattern as well if not used
    course = Course.objects.get_by_id(course_id=pk)

    course_form = CourseForm()
    course_form['description'].initial = course.description
    course_form['price'].initial = course.price

    context = {
        'course_form': course_form,
    }

    return render
