from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied, SuspiciousOperation
from django.core.files.storage import FileSystemStorage
from django.db import IntegrityError
from django.shortcuts import render, HttpResponse, HttpResponsePermanentRedirect, get_object_or_404, reverse
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _
from formtools.wizard.views import SessionWizardView
from formtools.wizard.forms import ManagementForm
import json
import logging
import os

# import models
from courses.models import Course
from dining_table.models import DiningTable
from dinner.models import Dinner, DinnerSchedule, DiningMenu
from main.choices import Status
from main.models.user_activity import UserActivity
from menus.models import Menu, MenuItem, MenuPicture
from rating_system.models import Review, AverageRating

# import views
from main.views import fn_in_a_nutshell

# import forms
from dinner.forms import DinnerForm, SelectDiningVenueForm, DiningMenuFormset, DinnerOnlineSwitch
from menus.forms import MenuForm, MenuPictureForm, MenuPictureFormset, MenuItemFormset
from courses.forms import CourseForm, CoursePictureForm, CoursePictureFormset, NestedCourseFormset
from main.forms import FormtoolsDummyForm

# import functions
from main.src.logging_helpers import log_form_validation_errors

logger = logging.getLogger(__name__)

FORMS = {
    "intro": FormtoolsDummyForm,
    "dining_menu_formset": DiningMenuFormset,
    "menu_form": MenuForm,
    "menu_item_formset": FormtoolsDummyForm,
    "select_dining_venue_form": SelectDiningVenueForm,
    "dinner_form": DinnerForm,
    "dinner_schedule_form": FormtoolsDummyForm,
    "preview": FormtoolsDummyForm,
}

# Control the condition dict states. Check if the 'Create Menu' button was clicked to navigate to "menu_form".
# visible_dict is used, if 'menu_form' or 'menu_item_formset' shall be displayed and returns false in any other case.
visible_dict = {
    "intro": False,
    "dining_menu_formset": False,
    "menu_form": True,
    "menu_item_formset": True,
    "select_dining_venue_form": False,
    "dinner_form": False,
    "dinner_schedule_form": False,
    "preview": False
}


class CreateDinnerWizard(LoginRequiredMixin, SessionWizardView):
    """
    setup or update an event/dinner (i.e. dinner, brunch, ritual, ...)
    Combines existing menu, dining venue and add rule for dinner/events

    for new setting up new menus/dishes/venues, other views are required.
    """
    login_url = '/user/login/'
    redirect_field_name = 'next'

    file_storage = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, 'img/dinner/wizard'))

    form_list = list(FORMS.items())
    template_name = "dinner/create_dinner_wizard.html"

    instance_dict = {}
    condition_dict = {
        'menu_form': False,  # Initially, hide this step
        'menu_item_formset': False,  # Initially, hide this step
    }

    completed_steps = set()
    #menu_form = []  # todo: no clue, where and why this is needed but it is necessairy!
    dinner_schedules = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.dinner = None

    def validate_form_or_formset(self, form):
        form_valid = form.is_valid()

        if hasattr(form, 'formset'):
            formset_valid = form.formset.is_valid()
        else:
            # no FormSet present, so setting to True
            formset_valid = True

        if all([form_valid, formset_valid]):
            return True
        else:
            logger.debug("Creating log entry in 'save_menu'")
            log_form_validation_errors(form, context_label=self.steps.current)

            return self.render_revalidation_failure(self.steps.current, form)

    def validate_management_form(self):
        management_form = ManagementForm(self.request.POST, prefix=self.prefix)
        if not management_form.is_valid():
            raise SuspiciousOperation(_('ManagementForm data is missing or has been tampered.'))

        form_current_step = management_form.cleaned_data['current_step']
        if (form_current_step != self.steps.current and
                self.storage.current_step is not None):
            # form refreshed, change current step
            self.storage.current_step = form_current_step

    def save_menu(self, form, *args, **kwargs):
        """
        Save instances before reaching done(). Needed if objects are created and used during wizard.
        call this function, when Menu (parent object) and MenuItems (child objects) have been validated.
        """

        logger.debug(
            f"['save_menu' method] - current step: {self.steps.current}, next step: {self.steps.next}")


        if self.steps.current == 'menu_item_formset':
            """
            save the menu with the courses and return to step 'dining_menu_formset'
            """
            # extract and prepare menu_form data
            logger.debug(f"debug: {self.storage.get_step_data(step='menu_form')}")
            menu_form_data = self.get_cleaned_data_for_step(step='menu_form')
            menu_form_data['slug'] = slugify(menu_form_data['name'])
            menu_form_data['creator'] = self.request.user
            menu_tags = menu_form_data.pop('tags')
            menu_form_data.pop('menu_item')

            menu_picture_data = {
                'x': menu_form_data.pop('x', None),
                "y": menu_form_data.pop('y', None),
                "width": menu_form_data.pop('width', None),
                "height": menu_form_data.pop('height', None),
                'pic_orig': menu_form_data.pop('pic_orig', None),
            }

            try:
                # store menu_form data to database
                menu = Menu.objects.create(**menu_form_data)
                # save tags (m2m field)
                menu.tags.set(menu_tags)
            except IntegrityError as err:
                # Form error: add error message to form and re-render it
                form = self.get_form('menu_form', data=self.storage.get_step_data(step='menu_form'), files=self.storage.get_step_files(step='menu_form'))
                form.add_error('name', _("This name already exists. Choose another one."))
                return self.render_revalidation_failure(step='menu_form', form=form)

            # extract and prepare image field data.
            menu_image_field = {'pic_orig': self.storage.get_step_files('menu_form')['menu_form-pic_orig']}

            # create a form Instance (makes cropping and saving easier)
            menu_picture_form = MenuPictureForm(data=menu_picture_data, files=menu_image_field)

            if self.validate_form_and_formset(menu_picture_form):
                menu_picture = menu_picture_form.save(menu_instance=menu, commit=False)
                menu_picture.menu = menu
                menu_picture.save()

            # get the courses/menu_item formset
            menu_item_formset = self.get_cleaned_data_for_step(step='menu_item_formset')

            menu_items_to_keep = []
            for form_in_formset in menu_item_formset:
                # create or update the course
                course, created = Course.objects.create_or_update_course(form_in_formset, self.request.user)  # custom function to create or update courses

                course_picture_data = {
                    'x': form_in_formset.pop('x'),
                    "y": form_in_formset.pop('y'),
                    "width": form_in_formset.pop('width'),
                    "height": form_in_formset.pop('height'),
                    'pic_orig': form_in_formset.pop('pic_orig'),
                }

                course_image_field = {'pic_orig': self.storage.get_step_files('menu_form')['menu_form-pic_orig']}
                course_picture_form = CoursePictureForm(data=course_picture_data, files=course_image_field)

                # save the menu_item/m2m field (i.e. save course to menu)

                menu_item_data = {
                    'description': form_in_formset.get("description"),
                    'course_type': form_in_formset.get("course_type"),
                    'price': form_in_formset.get("price"),
                    "course_position": form_in_formset.get('ORDER'),
                }

                menu_item, created = MenuItem.objects.update_or_create(menu=menu, course=course, defaults=menu_item_data)

                tag_list = form_in_formset.get("tags")  # Adjust this based on your actual form data
                menu_item.tags.set(tag_list)
                menu_item.save()  # Save the menu item to persist the changes

                # Add the primary key to the list for deletion later
                menu_items_to_keep.append(menu_item.pk)

                if course_picture_form.is_valid():
                    course_picture = course_picture_form.save(course=course, commit=False)
                    course_picture.course = course
                    course_picture.save()
                else:
                    logger.info(f"Course Picture Form is not valid: {course_picture_form.errors}")

            # Delete the accumulated MenuItem instances
            MenuItem.objects.filter(menu=menu, course=course).exclude(pk__in=menu_items_to_keep).delete()

            self.condition_dict['menu_form'] = False
            self.condition_dict['menu_item_formset'] = False

            """self.storage.set_step_data(step='menu_form', cleaned_data={})
            self.storage.set_step_files(step='menu_form', files={})
            self.storage.set_step_data(step='menu_item_formset', cleaned_data={})
            self.storage.set_step_files(step='menu_item_formset', files={})"""

            return True # Success todo: should return true or "self.render_goto_step('dining_menu_formset')"

        logger.debug(f"save_menu method - current step: {self.steps.current}\nsave_menu method - next step: {self.steps.next}")

        return

    def dispatch(self, request, *args, **kwargs):
        # check permission
        if 'pk' in kwargs:
            self.dinner = get_object_or_404(Dinner, pk=kwargs['pk'])

            # Check if the user is either the creator or an admin
            if request.user != self.dinner.host and not request.user.is_staff:
                raise PermissionDenied()

        return super().dispatch(request, *args, **kwargs)

    def get(self, *args, **kwargs):
        """
        Reset your variable here upon reload of the process. This resets all when the wizard is restarted.
        """

        logger.info("CreateDinnerWizard View initialized")
        logger.debug("CreateDinnerWizard View initialized")

        self.completed_steps.clear()
        self.dinner_schedules.clear()

        pk = self.kwargs.get('pk', None)
        dinner = Dinner.objects.get_dinner_by_id(dinner_id=pk)

        if pk:
            for step in FORMS.keys():
                # todo: I tried to make the wizard accept mark all steps as finished
                pass

        if dinner:
            # only owner, admin or superuser can edit
            if not any([self.request.user == dinner.host, self.request.user.is_admin, self.request.user.is_superuser]):
                # todo: check relevance of this if statement
                logger.debug("Todo: is this coode even reachable and relevant?")
                raise PermissionDenied()

        # Call the parent get method to handle the rest of the logic
        return super(CreateDinnerWizard, self).get(*args, **kwargs)

    def post(self, *args, **kwargs):
        goto_step = self.request.POST.get('wizard_goto_step')
        next_step = self.steps.next

        logger.info("CreateDinnerWizard View initialized")
        logger.debug(f"####################\nCreateDinnerWizard - debugging post request: \nargs -> {args}, \nkwargs -> {kwargs}, \ncurrent step -> {self.steps.current}, \nwizard_goto_step -> {goto_step}\n####################")

        # Update visible steps in condition_dict
        if goto_step:
            self.condition_dict['menu_form'] = visible_dict.get(goto_step)
            self.condition_dict['menu_item_formset'] = visible_dict.get(goto_step)
        else:
            self.condition_dict['menu_form'] = visible_dict.get(next_step)
            self.condition_dict['menu_item_formset'] = visible_dict.get(next_step)

        # === MENU FORM STEP ===
        if visible_dict.get(self.steps.current) and self.steps.current == 'menu_form':
            # todo: check if this is only for debugging purpuses.
            # Check if form was refreshed
            self.validate_management_form()

            form = self.get_form(data=self.request.POST, files=self.request.FILES)

            # and try to validate
            logger.debug(f"menu_form step 1")
            if self.validate_form_or_formset(form):
                logger.debug(f"menu_form {form.is_valid()}, saving form to storage")
                # if the form is valid, store the cleaned data and files.
                self.storage.set_step_data(self.steps.current, self.process_step(form))
                self.storage.set_step_files(self.steps.current, self.process_step_files(form))

                logger.debug(f"menu_form cleaned_data -> {self.get_cleaned_data_for_step('menu_form')}")

            if goto_step:
                return self.render_goto_step(goto_step)
            else:
                return self.render_next_step(form)

        # === MENU ITEM FORMSET STEP ===
        elif self.steps.current == 'menu_item_formset':
            # check if form was refreshed
            self.validate_management_form()

            form = self.get_form(data=self.request.POST, files=self.request.FILES)

            # and try to validate
            logger.debug(f"menu_item_formset step 1")
            if self.validate_form_or_formset(form):
                logger.debug(f"menu_item_form {form.formset.is_valid()}, saving form to storage")
                # if the form is valid, store the cleaned data and files.
                self.storage.set_step_data(self.steps.current, self.process_step(form))
                self.storage.set_step_files(self.steps.current, self.process_step_files(form))

                logger.debug(f"menu_item_formset cleaned_data -> {self.get_cleaned_data_for_step('menu_item_form')}")

            if not goto_step == 'menu_form':
                self.save_menu(form)
                return self.render_goto_step('dining_menu_formset')

            if goto_step and goto_step in self.get_form_list():
                return self.render_goto_step(goto_step)
            else:
                return self.render_next_step(form)

        elif self.steps.current == 'dinner_schedule_form':
            logger.debug("dinner schedule: post")

            # extract the schedule from the custom form
            for index in range(1, 8):
                weekday = self.request.POST.get(f'weekday_{index}')
                if weekday:
                    from_hour = self.request.POST.get(f'from_hour_{index}')
                    if not from_hour == "":
                        weekday = self.request.POST.get(f'weekday_{index}')
                        to_hour = self.request.POST.get(f'to_hour_{index}')

                        if to_hour == "":
                            to_hour = None

                    self.dinner_schedules.append({
                        'weekday': weekday,
                        'from_hour': from_hour,
                        'to_hour': to_hour})
            logger.debug(f"post: {self.dinner_schedules}")

        return super().post(*args, **kwargs)


    def render_revalidation_failure(self, step, form, **kwargs):
        log_form_validation_errors(form, context_label=step)

        return super().render_revalidation_failure(step, form, **kwargs)

    def render(self, form, **kwargs):
        step_name = self.steps.current

        log_form_validation_errors(form, context_label=step_name)

        return super().render(form, **kwargs)

    def get_form(self, step=None, data=None, files=None):
        if step is None:
            step = self.steps.current

        logger.debug(f"debugging get_form: {self.request.POST.get('wizard_goto_step')}, {step}")

        if step == 'menu_form':
            # Parent model to MenuItem
            instances = self.get_form_instance(step)
            formset_queryset = instances.get('formset_instance', MenuPicture.objects.none())

            form_kwargs = self.get_form_kwargs(step)

            form = MenuForm(data=data, files=files, instance=instances['form_instance'], **form_kwargs)
            form.formset = MenuPictureFormset(data=data or None, files=files or None, prefix='formset', queryset=formset_queryset)

            return form

        elif step == 'menu_item_formset':
            # This step uses the NestedCourseFormset instead of MenuItemFormset
            initial_courses = []
            form_kwargs = self.get_form_kwargs(step)

            instances = self.get_form_instance(step)
            menu_items_qs = instances.get('formset_instance') # menu_items_qs

            if menu_items_qs:
                initial_courses = [menu_item.course for menu_item in menu_items_qs]

            course_qs = Course.objects.filter(pk__in=[course.pk for course in initial_courses])

            form = FormtoolsDummyForm()

            form.formset = NestedCourseFormset(
                data=data or None,
                files=files or None,
                queryset=menu_items_qs,
                prefix='formset'
            )
            return form

        return super().get_form(step, data, files)

    def create_instance_dict(self, pk):
        """
        custom method to load form instances. Has to be method, in order to be able to call pk variable.
        """

        instance_dict = {
            "intro": None,
            "select_dining_venue_form": Dinner.objects.get(pk=pk) if pk else None,
            "dinner_form": Dinner.objects.get(pk=pk) if pk else None,
            "menu_form": Menu.objects.get(pk=pk) if pk else Menu.objects.none(),
            "menu_item_formset": MenuItem.objects.get(pk=pk) if pk else MenuItem.objects.none(),
            "dining_menu_formset": DiningMenu.objects.filter_dining_menu_by_dinner(dinner_id=pk),
            "dinner_schedule_form": None,
            "preview": None,
        }

        logger.debug(f"create_instance_dict: {MenuItem.objects.filter_by_dinner(dinner_id=pk)} / {MenuItem.objects.none()}")

        self.instance_dict = instance_dict

    def get_form_instance(self, step):
        pk = self.kwargs.get('pk')
        self.create_instance_dict(pk)
        logger.debug(f"get_form_instance #1: {step}")

        if step in ('menu_item_formset', 'menu_form'):
            menu_qs = self.instance_dict.get('menu_form')
            menu_item_qs = self.instance_dict.get('menu_item_formset')

            # Try to get a concrete instance
            menu_instance = menu_qs.first() if hasattr(menu_qs, 'first') else menu_qs
            if not menu_instance:
                menu_instance = Menu() # <-- In case there is no instance, a dummy model is passed (instead of as 'None', which breaks the code)
            forms = {
                'form_instance': menu_instance,
                'formset_instance': menu_item_qs.first() if hasattr(menu_item_qs, 'first') else menu_item_qs,
            }
            logger.debug(f"get_form_instances #2: {forms}")

            return forms

        elif step == 'menu_item_formset':
            return self.instance_dict.get('menu_item_formset', None)
        else:
            return self.instance_dict.get(step, None)

    def get_form_prefix(self, step=None, form=None):
        # Determine the current step if it's not provided
        if step is None:
            step = self.steps.current

        # Define custom prefixes based on the step name
        if step == 'dining_menu_formset':
            return 'dining_menu'
        elif step == 'menu_item_formset':
            return 'menu_item'
        else:
            return super().get_form_prefix(step, form)

    def get_form_kwargs(self, step=None):
        kwargs = super().get_form_kwargs(step)

        if step in ['dinner_form']:
            # Pass the user object to the form's __init__ method
            kwargs.update({'user': self.request.user})
        elif step == 'select_dining_venue_form':
            kwargs.update({'user': self.request.user})

        return kwargs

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

        # Define step titles here based on step names
        context['dinner_step_titles'] = {
            "intro": _("intro"),
            "dining_menu_formset": _("menu"),
            "select_dining_venue_form": _("location"),
            "dinner_form": _("dinner"),
            "dinner_schedule_form": _("schedule"),
            "preview": _("preview"),
        }

        context['menu_step_titles'] = {
            "menu_form": _("menu"),
            "menu_item_formset": _("courses"),
        }
        context['title'] = _("create dinner")

        # define if create or update view
        context['update'] = False
        if self.kwargs.get('pk'):
            # pk is passed, so dinner is updated
            context['update'] = True

        if self.steps.current == 'dining_menu_formset':
            context['user_menus'] = Menu.objects.filter_by_creator(user_id=self.request.user.id)
            context['show_edit_button'] = True

        elif self.steps.current == 'dinner_schedule_form':
            # Dinner schedule is not based on a ModalForm, so it is populated manually
            # declare dinner schedules dictionary
            pk = self.kwargs.get('pk')
            dinner_schedules = DinnerSchedule.objects.filter(dinner=pk)
            dict_schedules = {}

            for schedule in dinner_schedules:
                dict_schedules[schedule.weekday] = schedule

            context['dict_schedules'] = dict_schedules
            context['weekdays'] = DinnerSchedule.DAYS_OF_WEEK

        elif self.steps.current == 'preview':
            collected_data = {}
            for step in self.get_form_list():
                form_data = self.get_cleaned_data_for_step(step)
                collected_data[step] = form_data

            context['collected_data'] = collected_data

        return context

    def done(self, form_list, **kwargs):
        logger.debug("done!")
        # Convert the list of tuples into a dictionary
        form_dict = {}
        for form in form_list:
            if not isinstance(form, FormtoolsDummyForm):
                try:
                    form_dict.update(form.cleaned_data)
                except Exception as err:
                    logger.debug(f" form_dict: {err}, {form_dict}, {form.cleaned_data}")
                    if isinstance(form, DiningMenuFormset):
                        formset = form

        form_dict['host'] = self.request.user
        form_dict["slug"] = slugify(form_dict['name'])
        seats = form_dict.pop('seats')
        dinner_id = self.kwargs.get('pk')
        dinner, created = Dinner.objects.update_or_create(pk=dinner_id, defaults=form_dict)

        # get seat count of dining table & save new value
        defaults = {
            'total_seats': seats,
            'dining_venue': dinner.dining_venue,
            'description': '',
            'status': 0,
        }

        dining_table = DiningTable.objects.filter_dining_tables_by_venue(dining_venue_id=dinner.dining_venue.id).first()

        if dining_table:
            # dining_table instance exists
            dining_table, created = DiningTable.objects.update_or_create(pk=dining_table.id, defaults=defaults)
        else:
            # dining_table instance does not exist
            dining_table = DiningTable.objects.create(**defaults)

        # get the menus and associate them to the event/dinner
        if formset.is_valid():
            for form in formset:
                if form.cleaned_data.get('DELETE'):
                    form.instance.delete()
                elif form.has_changed():
                    defaults = {'menu': form.cleaned_data.get('menu'),
                                'price': form.cleaned_data.get('price')}
                    menu = Menu.objects.get_by_id(menu_id=form.cleaned_data.get('menu').id)
                    dining_menu, created = DiningMenu.objects.update_or_create(dinner=dinner, menu=menu, defaults=defaults)
        else:
            logger.info("Formset validation failed: ", formset.errors)

        tmp_weekdays = list(range(1, 8))
        logger.debug("initial: ", tmp_weekdays)
        for schedule in self.dinner_schedules:
            logger.debug(f"schedule: {schedule}, weekday {schedule.get('weekday')}")
            DinnerSchedule.objects.update_or_create(dinner=dinner,
                                                    weekday=schedule.get('weekday'),
                                                    defaults=schedule)
            try:
                tmp_weekdays.remove(int(schedule.get('weekday')))
            except ValueError as err:
                logger.info(f"{err}, {tmp_weekdays}, {int(schedule.get('weekday'))}")

        # todo: implement custom form validation for schedule (from_ & to_hour)
        logger.debug(f"weekdays: {tmp_weekdays}")
        schedule = DinnerSchedule.objects.delete_schedule_from_dinner_and_weekday(dinner_id=dinner.id, weekday=tmp_weekdays)

        return render(self.request, 'main/host/host_cockpit.html')


@login_required(login_url='login')
def list_dinners_user(request):
    User = get_user_model()
    current_user = User.objects.get(id=request.user.id)

    dinners = Dinner.objects.filter_dinner_by_user(user=current_user)

    context = {
        'dinners': dinners,
    }

    return render(request, 'dinner/partials/_list_dinners_as_cards.html', context)
    return render(request, 'dinner/partials/_list_dinners_as_table.html', context)


def list_dinners_as_table(request):
    # make sophisticated query
    dinners = Dinner.objects.all()

    context = {
        'dinners': dinners,
    }

    return render(request, 'dinner/partials/_list_dinners_as_table.html', context)


def list_dinners_as_map(request):
    # make sophisticated query
    dinners = Dinner.objects.all()

    context = {
        'dinners': dinners,
    }

    return render(request, 'dinner/templates/dinner/list_dinners_as_map.html', context)


@login_required(login_url='login')
def delete_dinner(request, pk):
    dinner = Dinner.objects.get_dinner_by_id(dinner_id=pk)

    if request.method == "DELETE":
        has_permissions = Dinner.objects.has_permissions(dinner_id=dinner.id, user=request.user)

        if any([has_permissions,
                request.user.is_admin,
                request.user.is_superuser]):
            dinner.delete()
        else:
            raise PermissionDenied()

        return HttpResponse(
            status=204,
            headers={
                'hx-trigger': json.dumps({
                    "dinnerChanged": None,
                    "showMessage": f"Dining venue '{dinner}' was successfully deleted."
                })
            })

    context = {'item': dinner}

    return render(request, 'main/components/delete_form.html', context)


def dinner_detail(request, pk, slug):
    dinner_instance = get_object_or_404(Dinner, id=pk)

    if slug != dinner_instance.slug:
        return HttpResponsePermanentRedirect(dinner_instance.get_absolute_url())

    all_tags = set()
    count_seats = Dinner.objects.count_total_seats(dinner_id=pk)

    # get all reviews
    dinner_reviews = Review.objects.get_reviews_by_content_type(content_type=dinner_instance, object_id=dinner_instance.id)

    logger.debug(f"dinner_reviews: {dinner_reviews}")

    # get all dinner related images
    all_images, dinner_images, menu_images, course_images = Dinner.objects.filter_all_pictures_of_dinner(dinner_id=dinner_instance.id)
    # get dining menus
    dining_menus = DiningMenu.objects.filter_dining_menu_by_dinner(dinner_id=dinner_instance)  # todo: there can be multiple menus, not only one

    try:
        # get all course tags
        courses = [dining_menu.menu.menu_item.all() for dining_menu in dining_menus if dining_menu is not None][0]
    except IndexError as err:
        courses = Course.objects.none()

    try:
        # get all menu tags
        [all_tags.add(tag) for dining_menu in dining_menus if dining_menu is not None for tag in dining_menu.menu.tags.names()]
    except Exception as err:
        logger.info(f"Error encountered while getting menu tags: {err}")

    try:
        if courses:
            [all_tags.add(tag) for course in courses for tag in course.tags.names()]
    except Exception as err:
        logger.info(f"Error encountered while getting course tags: {err}")

    blocked_dates = dinner_instance.blocked_and_next_date['blocked_dates']
    available_dates = Dinner.objects.filter_dinner_days(dinner_id=pk)

    context = {
        'steps': fn_in_a_nutshell,
        'title': dinner_instance.name,
        'dinner': dinner_instance,
        'meta': dinner_instance.as_meta(),
        'dinner_reviews': dinner_reviews,
        'blocked_dates': blocked_dates,
        'available_dates': available_dates,
        'count_seats': count_seats,
        'dinner_pictures': dinner_images,
        'menu_pictures': menu_images,
        'course_pictures': course_images,
        'images': all_images,
        'all_tags': all_tags,
        'method': 'detail'
    }

    UserActivity.objects.save_user_activity(request=request, obj=dinner_instance)

    return render(request, 'dinner/dinner_detail.html', context)


@login_required(login_url='login')
def dinner_detail_partial(request, pk, slug):
    """
    needed data:
    Host picture
    Host description

    Dinner picture
    Dinner description
    Dinner price
    Dinner schedule

    filter by location
    filter by schedule
    """
    dinner_instance = Dinner.objects.get_dinner_by_id(dinner_id=pk)
    count_seats = Dinner.objects.count_total_seats(dinner_id=pk)
    menu = dinner_instance.diningmenu_set.all()[0].menu
    menu_items = menu.menuitem_set.all()
    menu_pictures = menu.menupicture_set.all()
    course_pictures = menu_items[0].course.coursepicture_set.all()
    images = []

    for image in course_pictures:
        images.append(image)

    for image in menu_pictures:
        images.append(image)

    all_tags = set()

    for tag in menu.tags.names():
        all_tags.add(tag)

    for menu_item in menu_items:
        for tag in menu_item.course.tags.names():
            all_tags.add(tag)

    blocked_dates = Dinner.objects.filter_not_available_dinner_days(dinner_id=pk)
    available_dates = Dinner.objects.filter_dinner_days(dinner_id=pk)

    context = {
        'dinner': dinner_instance,
        'blocked_dates': blocked_dates,
        'available_dates': available_dates,
        'count_seats': count_seats,
        'menu_pictures': menu_pictures,
        'course_pictures': course_pictures,
        'images': images,
        'method': 'detail',
        'all_tags': all_tags,
    }

    return render(request, 'dinner/partials/dinner_detail.html', context)


@login_required(login_url='login')
def update_dinner_online_status(request, pk):
    """
    Update dinner online status using switch elements & AJAX requests
    """
    form_idx = request.POST.get('form-id', None)
    form_variables = {}
    is_success = False

    dinner = Dinner.objects.get_dinner_by_id(dinner_id=pk)

    if request.POST:
        if form_idx:
            form_id = f"id_dinner-status-{form_idx}"
            form_name = f'{form_id.replace("id_", "")}'

        logger.debug(f"Update Online Status: {request}, {request.POST}, {request.GET}, {form_id}")

        # create the form html code for the AJAX request.
        hx_vals = f"'form-id': '{form_idx}'"
        hx_vals = "{" + hx_vals + "}"
        form = f"<input id='{form_id}' name='{form_name}' hx-post='{reverse('update-dinner-online-status', args=[dinner.pk])}' hx-trigger='change' hx-target='#switch-placeholder-{form_idx}' hx-swap='innerHTML' hx-vals={hx_vals} class='form-check-input' type='checkbox' role='switch'>"

        status = request.POST.get(form_name, None)
        logger.debug(f"form: {form}, {status}")

        if status:
            dinner.status = Status.ONLINE
            dinner.save()
            is_success = True
        elif status is None:
            dinner.status = Status.OFFLINE
            dinner.save()
            is_success = True

        if is_success:
            return HttpResponse(
                form,
                status=204,
                headers={
                    'form-variables': json.dumps(form_variables),
                    'hx-trigger': json.dumps(
                        {"dinnerUpdated": None,
                         "showMessage": f"'{dinner.name}' is now {'online' if dinner.status == Status.ONLINE else 'offline'}."}
                    )}
            )
