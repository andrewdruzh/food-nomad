"""
File: user_profile/views.py
"""
import os.path

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.gis.geos import Point
from django.http import HttpResponse
from django.shortcuts import render
from django.utils.translation import gettext_lazy as _
import json
import logging

# Import methods
from main.src import geocoding

# Import forms
from user.forms import UserForm
from user_profile.forms import UserProfileForm, UserAddressForm, ProfilePictureForm

# Import models
from user_profile.models.user_addresses import UserAddress, GeoLocation
from dining_table.models import DiningVenue
from dinner.models import Dinner

User = get_user_model()
logger = logging.getLogger(__name__)

@login_required(login_url='login')
def update_user_profile(request):
    modal_title = _("Update User Profile")
    modal_help_text = _(
        "Action required: Share insights and details about yourself to deepen understanding between you and your host or guest. "
        "Sharing this information enriches the connection and communication within your hosting or guest experience."
    )
    modal_size = 'modal-content'
    modal_form_url = "user_profile/partials/user_profile_form.html"

    current_user = request.user

    # Instantiate the forms
    user_profile_form = UserProfileForm(request.POST or None, instance=current_user.userprofile)
    home_address_instance = UserAddress.objects.get_home_address(user_id=current_user.id)

    if home_address_instance:
        is_dining_venue = bool(DiningVenue.objects.is_dining_venue(address_id=home_address_instance.id))
    else:
        is_dining_venue = True  # default value is "True" for new users

    home_address_form = UserAddressForm(request.POST or None,
                                        instance=home_address_instance,
                                        initial={'is_dining_venue': is_dining_venue}
                                        )

    # Set required fields
    required_fields = ['birthdate', 'description']

    for field in required_fields:
        if field in user_profile_form.fields:
            user_profile_form.fields[field].required = True

    if request.POST:
        if user_profile_form.is_valid() and home_address_form.is_valid():
            profile = user_profile_form.save(commit=False)
            profile.email = current_user
            profile.save()

            home_address = home_address_form.save(commit=False)
            home_address.email = current_user
            home_address.home_address = True
            logger.debug(f"update profile -> {home_address.is_dining_venue}") # todo: there is a bug -> is_dining_venue is not set properly
            home_address.address_type = UserAddress.AddressType.HOME
            home_address.save()

            return HttpResponse(
                status=204,
                headers={
                    'hx-trigger': json.dumps(
                        {
                            "userProfileUpdated": None,
                            "showMessage": "User Profile successfully updated!"}
                    )
                }
            )

    # Prepare context
    context = {
        "user_profile_form": user_profile_form,
        "home_address_form": home_address_form,
        'modal_title': modal_title,
        'modal_form_url': modal_form_url,
        'modal_size': modal_size,
        'modal_form_id': 'user-profile-form',
        'modal_footer_save_button_submit': True,
        "modal_footer_button_close": True,
        "modal_footer_button_close_and_save": False,
        "modal_footer_button_edit": False,
        "modal_script": [],
        "modal_formprefix": "",
        "target_edit": "#modal-placeholder-xl",
        "modal_help_text": modal_help_text,
        "request_path": request.path,
    }

    return render(request, "main/components/modal.html", context)


@login_required(login_url='login')
def user_profile_cockpit(request):
    """
    load user profile cockpit
    """
    context = {
        'title': _("user profile")
    }

    return render(request, 'user_profile/user_profile_cockpit.html', context)


def user_profile_detail(request, pk):
    """
    show user profile details to users
    """
    user = User.objects.get(id=pk)
    user_dinners = Dinner.objects.filter_dinner_by_user(user=user)

    context = {
        'user': user,
        'ratings': "",
        'user_dinners': user_dinners,
    }

    return render(request, 'user_profile/user_profile_detail.html', context)


@login_required(login_url='login')
def hx_user_information(request):
    # set variables
    current_user = User.objects.get(id=request.user.id)

    # get instances
    user_addresses = UserAddress.objects.filter_by_user(user_id=request.user.id)
    dining_table_addresses = UserAddress.objects.filter_dining_table_addresses(user_id=request.user.id)
    home_address_instance = UserAddress.objects.get_home_address(user_id=request.user.id)

    # initialize forms
    user_form = UserForm(request.POST or None,
                         instance=current_user)

    user_profile_form = UserProfileForm(request.POST or None, request.FILES or None, instance=current_user.userprofile)

    if home_address_instance:
        is_dining_venue = bool(DiningVenue.objects.is_dining_venue(address_id=home_address_instance.id))
    else:
        is_dining_venue = True  # default value is "True" for new users

    home_address_form = UserAddressForm(request.POST or None,
                                        instance=home_address_instance,
                                        initial={'is_dining_venue': is_dining_venue},
                                        prefix="profile_")

    if request.POST:
        if all([user_form.is_valid(), user_profile_form.is_valid(), home_address_form.is_valid()]):

            if user_form.has_changed():
                user_data = user_form.save(commit=False)
                user_data.email = current_user.email
                user_data.save()

            if user_profile_form.has_changed():
                user_profile = user_profile_form.save(commit=False)
                user_profile.email = request.user
                user_profile.save()

            if all([home_address_form.has_changed(), home_address_form.cleaned_data.get('address_1', None)]):
                # todo: checking for 'home_address_form.cleaned_data.get('address_1', None)' is only a workaround
                address = home_address_form.save(commit=False)
                address.address_type = 'h'
                address.email = current_user
                address.save()

                if address.is_dining_venue:
                    # only if address is marked as dining venue, you can use it as dining table
                    default = {'status': 1}  # 1: active
                    DiningVenue.objects.update_or_create(dining_venue=address, defaults=default)
                else:
                    default = {'status': 0}  # 0: suspended i.e. inactive
                    DiningVenue.objects.update_or_create(dining_venue=address, defaults=default)

                try:
                    # geocoding and saving coordinates to database
                    location = geocoding.addr_2_location(address.full_address)
                    GeoLocation.objects.update_or_create(user_address=address,
                                                         defaults={'geom': Point(location.longitude, location.latitude)}
                                                         )
                except Exception as err:
                    print(f"Geolocating failed: {err}")

            return HttpResponse(
                status=204,
                headers={
                    'hx-trigger': json.dumps({
                        "userProfileChanged": None,
                        "showMessage": f"The user profile for '{current_user.full_name}' was updated."
                    })
                })

        else:
            # Form(s) is/are not valid
            # adding context variables
            context = {'user_form': user_form,
                       'user_profile_form': user_profile_form,
                       'home_address_form': home_address_form,
                       'dining_table_addresses': dining_table_addresses,
                       'user_addresses': user_addresses}

            return render(request, 'user_profile/partials/user_information_form.html', context)

    # adding context variables
    context = {'user_form': user_form,
               'user_profile_form': user_profile_form,
               'home_address_form': home_address_form,
               'dining_table_addresses': dining_table_addresses,
               'user_addresses': user_addresses}

    return render(request, 'user_profile/partials/user_information_details.html', context)


def hx_skills_and_interests(request):
    context = {}

    return render(request, 'user_profile/partials/user_skills_and_interests.html', context)


@login_required(login_url='login')
def create_address(request):
    current_user = User.objects.get(id=request.user.id)
    address_form = UserAddressForm(request.POST or None)
    action = 'POST'

    if address_form.is_valid():
        address = address_form.save(commit=False)
        address.email = current_user
        address.save()

        if address_form.cleaned_data.get('is_dining_venue'):
            try:
                default = {'status': 1}  # 1: active
                DiningVenue.objects.update_or_create(dining_venue=address, defaults=default)

            except Exception as err:
                print(f"Error with dining venue: {err}")
        else:
            default = {'status': 0}  # 0: suspended i.e. inactive
            DiningVenue.objects.update_or_create(dining_venue=address, defaults=default)

        try:
            # geocoding and saving coordinates to database
            location = geocoding.addr_2_location(address.full_address)
            GeoLocation.objects.update_or_create(user_address=address,
                                                 defaults={
                                                     'geom': Point(location.latitude, location.longitude)
                                                 })

            return HttpResponse(
                status=204,
                headers={
                    'hx-trigger': json.dumps(
                        {"userAddressChanged": None,
                         "showMessage": "address was successfully added."}
                    )}
            )
        except AttributeError as err:
            print(f"Geocoding failed. Probably wrong address was passed: {err}")
        except Exception as err:
            print(f"Error while saving address: {err}")
    else:
        print("address invalid: ", address_form.errors)

    context = {
        'address_form': address_form,
        'action': action
    }

    return render(request, 'user_profile/user_address_modal.html', context)


def address_detail(request, pk):
    address = UserAddress.objects.get(id=pk)
    context = {'address': address}

    return render(request, 'user_profile/partials/address_detail.html', context)


@login_required(login_url='login')
def list_addresses(request):
    addresses = UserAddress.objects.filter_by_user(user_id=request.user)

    context = {"addresses": addresses}

    return render(request, 'user_profile/partials/user_addresses_list.html', context)


@login_required(login_url='login')
def update_address(request, pk):
    action = 'UPDATE'
    address_instance = UserAddress.objects.get(id=pk)

    is_dining_venue = bool(DiningVenue.objects.is_dining_venue(address_id=address_instance.id))
    address_form = UserAddressForm(request.POST or None, instance=address_instance, initial={'is_dining_venue': is_dining_venue})

    if request.POST:
        if address_form.is_valid():
            if any([address_form.has_changed(), is_dining_venue != address_form.cleaned_data.get('is_dining_venue')]):

                address = address_form.save(commit=False)
                address.dining_address = address_form.cleaned_data.get('is_dining_venue')
                address.save()

                if address_form.cleaned_data.get('is_dining_venue'):
                    default = {'status': 1}  # 1: active
                else:
                    default = {'status': 0}  # 0: suspended i.e. inactive

                DiningVenue.objects.update_or_create(dining_venue=address, defaults=default)

                # geocoding and saving coordinates to database
                location = geocoding.addr_2_location(address.full_address)

                if location is not None:
                    GeoLocation.objects.update_or_create(user_address=address,
                                                         defaults={
                                                             'geom': Point(location.latitude, location.longitude)
                                                         })

                return HttpResponse(
                    status=204,
                    headers={
                        'hx-trigger': json.dumps({
                            "userAddressChanged": None,
                            "showMessage": "address was successfully updated."
                        })}
                )

    context = {'action': action,
               'address_form': address_form}

    return render(request, 'user_profile/user_address_modal.html', context)


@login_required(login_url='login')
def delete_address(request, pk):
    address = UserAddress.objects.get(id=pk)

    if request.method == 'DELETE':
        address.delete()

        return HttpResponse(
            status=204,
            headers={
                'hx-trigger': json.dumps({
                    'userAddressChanged': None,
                    'showMessage': f"address was successfully deleted: {address.full_address}"
                })}
        )

    context = {'item': address}

    return render(request, 'main/components/delete_form.html', context)


@login_required(login_url='login')
def hx_upload_profile_picture(request):
    current_user = User.objects.get(id=request.user.id)
    image_form = ProfilePictureForm(request.POST or None,
                                    request.FILES or None,
                                    instance=current_user.userprofile)

    context = {
        'image_form': image_form,
    }

    if request.POST:
        if image_form.is_valid():
            image = image_form.save(commit=False, user_profile=current_user.userprofile)
            image.email = current_user
            image.save()

            return HttpResponse(
                status=204,
                headers={
                    'hx-trigger': json.dumps({
                        'profilePictureChanged': None,
                        'showMessage': 'profile picture was updated.'
                    })
                })

    return render(request, 'user_profile/partials/profile_pic_upload_modal.html', context)


@login_required(login_url='login')
def hx_upload_profile_picture_cropped(request):
    current_user = User.objects.get(id=request.user.id)
    image_form = ProfilePictureForm(request.POST or None,
                                    request.FILES or None,
                                    instance=current_user.userprofile)

    context = {
        'image_form': image_form,
    }
    if request.POST:
        if image_form.is_valid():

            image = image_form.save(commit=False)
            image.email = current_user
            image.save()

            return HttpResponse(
                status=204,
                headers={
                    'hx-trigger': json.dumps({
                        'profilePictureChanged': None,
                        'showMessage': 'profile picture was updated.'
                    })
                })
        else:
            print("image form not valid: ", image_form)
    return render(request, 'user_profile/partials/profile_pic_upload_modal_cropper.html', context)


@login_required(login_url='login')
def hx_load_profile_picture(request):

    return render(request, 'user_profile/partials/profile_pic_render.html')

