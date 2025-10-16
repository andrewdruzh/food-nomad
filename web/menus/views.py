"""
file: menus/view.py
reference: https://medium.com/all-about-django/adding-forms-dynamically-to-a-django-formset-375f1090c2b0
"""
import uuid

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError
from django.shortcuts import render, HttpResponse, HttpResponseRedirect, redirect, get_object_or_404
from django.utils.text import slugify
from django.utils import translation
from django.urls import reverse
from django.utils.html import escape
from django.utils.translation import gettext_lazy as _
from django.http import Http404, HttpResponseNotFound
import json
import logging
from main.i18n.utils import make_translated_forms

# import models
from menus.models import Menu, MenuItem, MenuPicture
from courses.models import Course

# import forms
from courses.forms import CoursePictureFormset
from main.forms import CompositeFormSetManager
from menus.forms import MenuForm, MenuItemForm, MenuItemFormset, MenuPictureFormset


User = get_user_model()
logger = logging.getLogger(__name__)

def list_menus(request):
    """
    list menus
    """
    menus = Menu.objects.filter_by_creator(user_id=request.user.id)

    context = {
        'menus': menus,
        "show_edit_button": True,
    }

    return render(request, 'menus/partials/list_menus.html', context)


@login_required(login_url='login')
def create_menu_with_courses_old(request):
    """
    add menu and its associated dishes
    """
    action = 'POST'
    prefix_menu_item = 'menu_item'

    # initializing & pre-populate forms
    menu_form = MenuForm(request.POST or None)

    menu_item_formset = MenuItemFormset(
        data=request.POST or None,
        files=request.FILES or None,
        queryset=MenuItem.objects.none(),
        prefix=prefix_menu_item,
    )
    if request.POST:
        logger.debug(f"create_menu_with_courses -> POST")
        if menu_form.is_valid() and menu_item_formset.is_valid():
            current_user = User.objects.get(id=request.user.id)

            # menu will be saved first. It is used as parent object for its courses.
            menu = menu_form.save(commit=False)
            menu.creator = current_user
            menu_form.save_m2m()
            try:
                menu.save()

                # Save the tags M2M field separately
                tags_data = menu_form.cleaned_data['tags']
                menu.tags.set(tags_data)
            except IntegrityError as err:
                menu_form.add_error('name', "Name already exists. Please, try another one.")
                menu_form.add_error('slug', "Name already exists. Please, try another one.")

                context = {
                    'action': action,
                    'menu_form': menu_form,
                    'menu_item_formset': menu_item_formset,
                }

                return render(request, 'menus/partials/update_menu_courses_partial.html', context)
        else:
            context = {
                'action': action,
                'menu_form': menu_form,
                'menu_item_formset': menu_item_formset,
            }

            return render(request, 'menus/partials/update_menu_courses_partial.html', context)

        if menu_item_formset.is_valid():
            for menu_item_form in menu_item_formset:
                created = False
                if menu_item_form.is_valid():
                    """
                    save form data to local variables
                    """
                    course_id = menu_item_form.cleaned_data.get('course_id')
                    update_course = menu_item_form.cleaned_data.get('update_course')

                    course_form_data = {
                        'name': menu_item_form.cleaned_data.get("course_name"),
                        'slug': slugify(menu_item_form.cleaned_data.get("course_name")),
                        'description': menu_item_form.cleaned_data.get("description"),
                        'type': menu_item_form.cleaned_data.get("course_type"),
                        'price': menu_item_form.cleaned_data.get("price"),
                        'creator': request.user,
                    }

                    if all([course_id, update_course is True]):
                        """update_menu_courses_partial
                        case 1) course exists and user wants to update menu item & the course
                        """
                        course, created = Course.objects.update_or_create(id=course_id, defaults=course_form_data)

                    elif all([course_id, update_course is False]):
                        """
                        case 2) course exists and user only wants to update menu item
                        """
                        course = Course.objects.get_by_id(course_id=menu_item_form.cleaned_data.get("course_id"))

                    else:
                        """
                        case 3) course does not exist.
                        """
                        if course_form_data.get('name'):
                            course = Course.objects.create(**course_form_data)
                            created = True

                    if created:
                        # Save the course tags M2M field, if course was updated or newly created
                        tags_data = menu_item_form.cleaned_data['tags']
                        course.tags.set(tags_data)

                    menu_item = menu_item_form.save(commit=False)
                    menu_item.course = course
                    menu_item.menu = menu
                    menu_item.course_position = menu_item_form.cleaned_data.get('ORDER')
                    menu_item.save()
                    menu_item_form.save_m2m()

        else:
            context = {
                'action': action,
                'menu_form': menu_form,
                'menu_item_formset': menu_item_formset,
            }

            return render(request, 'menus/partials/update_menu_courses_partial.html', context)

        logger.debug("Menu and menu_items saved")

        return HttpResponseRedirect(
            reverse('update-menu', args=[menu.id]),
            status=302,  # 204 -> no redirect; 302 -> redirect
            headers={
                'hx-trigger': json.dumps(
                    {"menuUpdated": None,
                     "showMessage": f"Menu {menu.name} was successfully created."}
                )}
        )

    context = {
        'action': action,
        'menu_form': menu_form,
        'menu_item_formset': menu_item_formset,
    }

    return render(request, 'menus/update_menu_courses.html', context)

@login_required(login_url='login')
def update_menu_with_courses_old(request, pk):
    """
    update menu and its associated dishes
    """
    action = 'UPDATE'
    prefix_menu_item = 'menu_item'

    # get instances
    menu_instance = Menu.objects.get(pk=pk)
    menu_item_instance = MenuItem.objects.filter(menu=menu_instance).order_by('course_position')

    # initializing & prepopulate forms
    menu_form = MenuForm(request.POST or None,
                         instance=menu_instance)

    # initialize formset and set initial data
    menu_item_formset = MenuItemFormset(
        data=request.POST or None,
        files=request.FILES or None,
        queryset=menu_item_instance,
        prefix=prefix_menu_item,
    )

    if menu_item_instance and not request.POST:
        # only do this on a GET request
        # prepopulate initial fields acccordingly
        for idx, form in enumerate(menu_item_formset):
            try:
                form.fields['course_name'].initial = menu_item_instance[idx].course.name
                form.fields['course_id'].initial = menu_item_instance[idx].course.id
            except IndexError as err:
                break

    if request.POST:
        if all([
            menu_form.is_valid(),
            menu_item_formset.is_valid()
        ]):
            created = False

            menu = menu_form.save(commit=False)  # menu will be saved first. It is used as parent object for its courses.
            menu_form.save_m2m()
            menu.save()

            # Save the tags M2M field separately
            tags_data = menu_form.cleaned_data['tags']
            menu.tags.set(tags_data)

            for menu_item_form in menu_item_formset:
                if menu_item_form.cleaned_data.get('DELETE'):
                    menu_item_form.instance.delete()
                else:
                    """
                    save form data to local variables
                    """
                    course_id = menu_item_form.cleaned_data.get('course_id')
                    update_course = menu_item_form.cleaned_data.get('update_course')

                    course_form_data = {
                        'name': menu_item_form.cleaned_data.get("course_name"),
                        'slug': slugify(menu_item_form.cleaned_data.get("course_name")),
                        'description': menu_item_form.cleaned_data.get("description"),
                        'type': menu_item_form.cleaned_data.get("course_type"),
                        'price': menu_item_form.cleaned_data.get("price"),
                        'creator': request.user,
                    }

                    if all([course_id, update_course is True]):
                        """
                        case 1) course exists and user wants to update menu item & the course
                        """
                        course, created = Course.objects.update_or_create(id=course_id, defaults=course_form_data)

                    elif all([course_id, update_course is False]):
                        """
                        case 2) course exists and user only wants to update menu item
                        """
                        course = Course.objects.get_by_id(course_id=menu_item_form.cleaned_data.get("course_id"))

                    else:
                        """
                        case 3) course does not exist.
                        """
                        course = Course.objects.create(**course_form_data)
                        created = True

                    if created:
                        # Save the course tags M2M field, if course was updated or newly created
                        tags_data = menu_item_form.cleaned_data['tags']
                        course.tags.set(tags_data)

                    menu_item = menu_item_form.save(commit=False)
                    menu_item.course = course
                    menu_item.menu = menu
                    menu_item.course_position = menu_item_form.cleaned_data.get('ORDER')
                    menu_item.save()
                    menu_item_form.save_m2m()

            return HttpResponseRedirect(
                reverse('host-cockpit'),
                status=302,  # 204 -> no redirect; 302 -> redirect
                headers={
                    'hx-trigger': json.dumps(
                        {"menuUpdated": None,
                         "showMessage": [f"Well done! Menu {menu.name} was successfully updated."]}
                    )}
            )

        else:
            logger.info("menu_form errors: ", [
                menu_form.errors,
                menu_item_formset.errors,
            ])

            context = {
                'action': action,
                'menu_form': menu_form,
                'menu_item_formset': menu_item_formset,
            }
            logger.debug("returning post request")

            return render(request, 'menus/partials/update_menu_courses_partial.html', context)

    context = {
        'action': action,
        'menu_form': menu_form,
        'menu_item_formset': menu_item_formset,
    }

    logger.debug("returning get request")

    return render(request, 'menus/update_menu_courses.html', context)


@login_required(login_url='login')
def delete_menu(request, pk):
    """
    Delete Menu, but leave dishes alone!
    """
    action = 'DELETE'
    menu = Menu.objects.get(pk=pk)

    if request.method == 'POST':
        if any([menu.creator == request.user,
                request.user.is_admin,
                request.user.is_superuser]):
            menu.delete()
        else:
            raise PermissionDenied()

        if request.htmx or request.headers.get("HX-Request"):
            return HttpResponse(
                status=204,
                headers={
                    'hx-trigger': json.dumps(
                        {"menuChanged": None,
                         "showMessage": f"Menu {menu.name} successfully deleted."}
                    )}
            )
        else:
            return HttpResponseRedirect(
                status=200,
                headers={
                    'HX-Redirect': reverse('list-menus'),
                    'hx-trigger': json.dumps(
                        {"menuChanged": None,
                         "showMessage": f"Menu {menu.name} successfully deleted."}
                    )}
            )

    context = {'item': menu,
               'action': action}

    return render(request, 'main/components/delete_form.html', context)


def menu_detail(request, pk, slug, as_modal=False):
    as_modal = bool(as_modal)

    """
    Use this method, if further checks are needed in the future... i.e. checking if menu.is_active or 
    menu.deleted_at is None. Otherwise use 'menu = Menu.objects.get_by_id(menu_id=pk)'
    """
    menu = get_object_or_404(Menu, pk=pk)
    if not menu:
        raise Http404(_("Menu not found"))

    context = {
        'menu': menu,
        'title': menu.name,
    }

    if as_modal:
        modal_context = {
            'trigger': "click",
            'target': "#modal-placeholder-xl",
            'post': f"menus/picture/upload/{menu.id}/",
            'modal_title': _(f"menu details"),
            'modal_form_url': "menus/partials/menu_detail.html",
            'modal_size': 'modal-content-xl',
            "modal_footer_button_close": False,
            "modal_footer_button_edit": True,
            "modal_footer_save_button_submit": False,
            "target_edit": "#modal-placeholder-xl",
            "request_path": f"",  # absolute url, reverse not working (I think)
        }

        context.update(modal_context)

        return render(request, 'main/components/modal.html', context)
    else:
        return render(request, 'menus/partials/menu_detail.html', context)


@login_required(login_url='login')
def upload_menu_picture(request, menu_id=None):
    """
    picture upload view used with a modal form.
    """

    try:
        # assert that str is a valid UUID
        menu_id = uuid.UUID(menu_id)

        menu = Menu.objects.get_by_id(menu_id=menu_id)
        menu_pictures = MenuPicture.objects.filter(menu=menu)
    except ValueError:
        if menu_id in [None, 'None']:
            menu = Menu.objects.none()
            menu_pictures = MenuPicture.objects.none()
        else:
            raise ValueError("ValueError: 'menu_id' is not a valid UUID and not NoneType")

    image_formset = MenuPictureFormset(
        data=request.POST or None,
        files=request.FILES or None,
        queryset=menu_pictures,
    )

    if request.POST:
        if image_formset.is_valid():
            if menu:
                for form in image_formset:
                    if form.has_changed():
                        try:
                            image = form.save(menu_instance=menu)
                        except Exception as err:
                            raise Exception(f"While trying to upload a menu picture through 'upload_menu_picture' view this error occurred: \nError Message: {err}, \nObject: {menu}, {type(menu)}")
                    else:
                        continue

                return HttpResponse(
                    status=204,
                    headers={
                        'closeModal': 'true',
                        'hx-trigger': json.dumps({
                            "menuChanged": None,
                            "showMessage": f"Images updated for '{menu.name}'."
                        })
                    })

        else:
            logger.info("Image_Formset: ", image_formset.errors, menu_id)

    context = {'image_formset': image_formset,
               'menu_images': menu_pictures,
               }

    logger.debug("form prefix: ", image_formset.prefix)

    modal_title = _("upload & crop images")
    modal_size = 'modal-content-xl'
    modal_form_url = "main/components/images/image_cropping_form.html"
    modal_save_button_classes = 'copy-images-to-main-page'

    modal_context = {
        'modal_title': modal_title,
        'modal_form_url': modal_form_url,
        'modal_size': modal_size,
        'modal_footer_save_button_submit': False,
        "modal_footer_button_close": True,
        "modal_footer_button_close_and_save": True,  # close and fire js event
        "modal_footer_button_edit": False,
        "modal_script": [],
        "modal_save_button_classes": modal_save_button_classes,
        "modal_formprefix": image_formset.prefix,
        "target_edit": "#modal-placeholder-xl",
        "request_path": f"",  # absolute url, reverse not working (I think)
    }

    context.update(modal_context)

    return render(request, 'main/components/modal.html', context)


def query_course_info_on_selection(request):
    """
    view for jquery ajax request. This function returns the form fields
    with the default values that are stored in database.
    """
    course_id = request.GET.get('selected_course')
    field_id = request.GET.get('field_id')
    if not course_id or not field_id:
        return HttpResponseNotFound()

    tmp_name = field_id.split('-')[:-1]

    # set 'price' & 'description' id's
    price_id = ["-".join(item for item in (tmp_name+['price']))][0]
    tags_id = ["-".join(item for item in (tmp_name+['tags']))][0]
    description_id = ["-".join(item for item in (tmp_name+['description']))][0]

    course = Course.objects.get_by_id(course_id=course_id)
    if not course:
        return HttpResponseNotFound()

    form = MenuItemForm(
        data=None,
        files=None,
        initial={f"description": course.description,
                 "price": course.price,
                 "tags": course.tags.all()
                 },
        request=request,
    )

    # reset form fields
    form.fields['price'].widget.attrs['id'] = price_id
    form.fields['price'].widget.attrs['name'] = str(price_id)
    form.fields['price'].widget.attrs['class'] = 'form-control'
    form.fields['tags'].widget.attrs['id'] = tags_id
    form.fields['tags'].widget.attrs['name'] = str(tags_id)
    form.fields['tags'].widget.attrs['class'] = 'form-control'
    form.fields['description'].widget.attrs['id'] = description_id
    form.fields['description'].widget.attrs['name'] = str(description_id)
    form.fields['description'].widget.attrs['class'] = "form-control"
    form.fields['description'].widget.attrs['style'] = "height: 125px"

    # Get course pictures
    from courses.models import CoursePicture
    course_pictures = CoursePicture.objects.filter(course=course)
    
    # Prepare pictures data for JSON
    pictures_data = []
    for pic in course_pictures:
        pictures_data.append({
            'id': str(pic.id),
            'pic_orig_url': pic.pic_orig.url if pic.pic_orig else None,
            'pic_1x1_url': pic.pic_1x1.url if pic.pic_1x1 else None,
            'pic_4x3_url': pic.pic_4x3.url if pic.pic_4x3 else None,
            'pic_16x9_url': pic.pic_16x9.url if pic.pic_16x9 else None,
            'alt_text': pic.alt_text or '',
        })

    return HttpResponse(
        form,
        headers={
            'form-variables': json.dumps(
                {"price_id": price_id,
                 "tags_id": tags_id,
                 "description_id": description_id,
                 "pictures": pictures_data,
                 }
            )})


def query_courses(request):
    """
    this view takes a string, which it gets from the form field 'search_text'. It  queries the database for matching
    items and creates a dropdown menu with the items
    """
    search_text = escape(request.GET.get('search_text', ''))
    field_id = request.GET.get('field_id')
    if not field_id:
        return HttpResponseNotFound()
    course_id = "-".join(field_id.split("-")[:-1]) + "-course"
    search_results = {'course': course_id, 'field_id': field_id}
    form_options = ''
    context = {}

    if len(search_text) == 0:
        form_options = ""
    else:
        if search_text == "*":
            qry_results = Course.objects.filter_user_and_public_courses(creator_id=request.user.id)
        else:
            qry_results = Course.objects.filter_by_name(search_text=search_text)
        for course in qry_results:
            form_options += (f'<li class="dropdown-item d-flex align-items-center gap-2 py-2" data-input-field-id="{field_id}" data-hidden-field-id="{course_id}" data-course-id="{course.id}">{course.name}</li>')

        context['course_list'] = search_results

    return HttpResponse(
        form_options,
        headers={
            'form-variables': json.dumps(search_results)
        }
    )


@login_required(login_url='login')
def create_menu_with_courses(request):
    # Ensure current language matches the URL prefix (avoids mixed-language UI)
    try:
        url_lang = translation.get_language_from_path(request.path_info)
        if url_lang and url_lang != translation.get_language():
            translation.activate(url_lang)
            request.LANGUAGE_CODE = url_lang
    except Exception:
        pass
    child_formsets = {
        "menu_pictures": {
            "formset_class": MenuPictureFormset,
            "fk_field": "menu"
        },
        "menu_items": {
            "formset_class": MenuItemFormset,
            "fk_field": "menu",
            "order_field": "course_position",
            "related_fk_actions": {
                "course": {
                    # No lambdas, just intent flags:
                    "action": "auto",  # options: "auto" (default), "always_update", "use_existing", "always_create"
                    "form_data_prefix": "course_",
                    # Optionally, allow per-form-flag if you want (optional)
                    "form_flag_field": "update_course",  # if present, use this form field as a boolean
                    "creation_field": "course_name" # default: 'name', which field name triggers creation if not existent in db
                },
            },
            "nested": {
                "course_pictures": {
                    "formset_class": CoursePictureFormset,
                    "fk_field": "course"
                }
            }
        }
    }

    logger.debug('\n.\n.\n.\n.\n')
    parent_instance_defaults = {'creator': request.user}
    logger.debug(parent_instance_defaults)

    logger.debug('-----VIEWS CREATE MENU WITH COURSES-----')
    logger.debug('Request Post: ', request.POST)
    logger.debug('Request Files: ', request.FILES)
    logger.debug('Request user', request.user)

    form_manager = CompositeFormSetManager(
        data=request.POST or None, files=request.FILES or None,
        instance=None,
        parent_form_class=MenuForm,
        parent_instance_defaults=parent_instance_defaults,
        child_formsets=child_formsets,
        request=request,
    )

    logger.debug(f"MenuItemFormset: forms={len(form_manager.child_formsets['menu_items'].forms)}")
    logger.debug(f"MenuItemFormset: total_form_count={form_manager.child_formsets['menu_items'].total_form_count()}")
    logger.debug(f"MenuItemFormset: initial_form_count={form_manager.child_formsets['menu_items'].initial_form_count()}")
    logger.debug(f"MenuItemFormset queryset: {form_manager.child_formsets['menu_items'].get_queryset()}")
    logger.debug('MenuItemFormset: request: ', form_manager.request)
    logger.debug('\n.\n.\n.\n.\n')

    form_manager.debug_structure()

    if request.POST:
        logger.debug('User: - ', request.user)
        logger.debug('User id', request.user.id)
        logger.debug('before is valid')
        if form_manager.is_valid():
            logger.debug('Successfully validated')
            form_manager.save()

            return HttpResponse(
                status=204,
                headers={
                    'hx-trigger': json.dumps({
                        "courseChanged": None,
                        "showMessage": f"Menu was successfully saved"
                    })
                })
        else:
            logger.info(f"Form is not valid: {form_manager.errors}")

            # Attempt merge: if a menu with the same slug exists for this user and
            # at least one course form has 'update_course' checked, then attach the
            # submitted courses to the existing menu instead of creating a duplicate.
            try:
                from django.utils.text import slugify as _slugify
                submitted_name = (request.POST.get('name') or '').strip()
                submitted_slug = _slugify(submitted_name) if submitted_name else None
            except Exception:
                submitted_slug = None

            # Detect any update_course flags in POST
            has_update_course = any(
                k.endswith('-update_course') and v in ['on', 'true', 'True', '1']
                for k, v in request.POST.items()
            )

            existing_menu = None
            if submitted_slug:
                try:
                    existing_menu = Menu.objects.filter(slug=submitted_slug, creator=request.user).first()
                except Exception:
                    existing_menu = None

            if existing_menu and has_update_course:
                # Re-run with existing instance to merge items into it
                merge_manager = CompositeFormSetManager(
                    data=request.POST or None, files=request.FILES or None,
                    instance=existing_menu,
                    parent_form_class=MenuForm,
                    parent_instance_defaults=parent_instance_defaults,
                    child_formsets=child_formsets,
                    request=request,
                )
                if merge_manager.is_valid():
                    merge_manager.save()
                    return HttpResponse(
                        status=204,
                        headers={
                            'hx-trigger': json.dumps({
                                "courseChanged": None,
                                "showMessage": f"Courses were added to existing menu '{existing_menu.name}'."
                            })
                        })
                else:
                    # Show validation errors from merge attempt
                    context = { 'form_manager': merge_manager }
                    with translation.override(getattr(request, 'LANGUAGE_CODE', None) or url_lang):
                        return render(request, 'menus/partials/_menu_item_with_pictures_composite.html', context)

    context = {
        'form_manager': form_manager,
    }

    with translation.override(getattr(request, 'LANGUAGE_CODE', None) or url_lang):
        return render(request, 'menus/partials/_menu_item_with_pictures_composite.html', context)


@login_required(login_url='login')
def update_menu_with_courses(request, pk):
    logger.debug('UPDATE_MENU_WITH_COURSE')
    menu = Menu.objects.get_by_id(menu_id=pk)

    child_formsets = {
        "menu_pictures": {
            "formset_class": MenuPictureFormset,
            "fk_field": "menu"
        },
        "menu_items": {
            "formset_class": MenuItemFormset,
            "fk_field": "menu",
            "order_field": "course_position",
            "related_fk_actions": {
                "course": {
                    # No lambdas, just intent flags:
                    "action": "auto",  # options: "auto" (default), "always_update", "use_existing", "always_create"
                    "form_data_prefix": "course_",
                    # Optionally, allow per-form-flag if you want (optional)
                    "form_flag_field": "update_course",  # if present, use this form field as a boolean
                    "creation_field": "course_name" # default: 'name', which field name triggers creation if not existent in db
                },
            },
            "nested": {
                "course_pictures": {
                    "formset_class": CoursePictureFormset,
                    "fk_field": "course"
                }
            }
        }
    }

    parent_instance_defaults = {'creator': request.user}

    form_manager = CompositeFormSetManager(
        data=request.POST or None, files=request.FILES or None,
        instance=menu,
        parent_form_class=MenuForm,
        parent_instance_defaults=parent_instance_defaults,
        child_formsets=child_formsets,
        request=request,
    )

    logger.debug(f"MenuItemFormset: forms={len(form_manager.child_formsets['menu_items'].forms)}")
    logger.debug(f"MenuItemFormset: total_form_count={form_manager.child_formsets['menu_items'].total_form_count()}")
    logger.debug(f"MenuItemFormset: initial_form_count={form_manager.child_formsets['menu_items'].initial_form_count()}")
    logger.debug(f"MenuItemFormset queryset: {form_manager.child_formsets['menu_items'].get_queryset()}")

    form_manager.debug_structure()

    if request.POST:
        if form_manager.is_valid():
            form_manager.save()

            return HttpResponse(
                status=204,
                headers={
                    'hx-trigger': json.dumps({
                        "courseChanged": None,
                        "showMessage": f"Menu was successfully saved"
                    })
                })
        else:
            logger.info(f"Form is not valid: {form_manager.errors}")

    context = {
        'form_manager': form_manager,
    }

    return render(request, 'menus/partials/_menu_item_with_pictures_composite.html', context)
