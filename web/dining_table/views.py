"""
file: dining_table/views.py
"""

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render, redirect, HttpResponse
from django.utils.translation import gettext_lazy as _
import json

# import models
from dining_table.models import DiningVenue, DiningTable
from user_profile.models import UserAddress

# import forms
from dining_table.forms import (
    DiningTableForm,
    DiningTableFormset,
    DiningVenueForm,
)
from dinner.forms import SelectDiningVenueForm
import logging


logger = logging.getLogger(__name__)
user = get_user_model()


def list_dining_venue(request):
    venues = DiningVenue.objects.all()

    context = {'venues': venues}

    return render(request, 'dining_table/dining_venue/list_dining_venue.html', context)


def create_dining_venue(request):
    current_user = user.objects.get(id=request.user.id)
    venue_form = DiningVenueForm(data=request.POST or None, user=current_user)

    if request.POST:
        if venue_form.is_valid():
            venue = venue_form.save()

            return HttpResponse(
                status=204,
                headers={
                    'hx-trigger': json.dumps({
                        'diningVenueAdded': None,
                        'showMessage': f'Venue {venue.dining_venue} has been added'
                    })
                })

    context = {
        'venue_form': venue_form
    }

    return render(request, 'dining_table/dining_venue/venue_modal.html', context)


def update_dining_venue(request, pk):
    # initialize variables
    dining_venue_instance = DiningVenue.objects.get_dining_venue_by_id(dining_venue_id=pk)
    user_address = dining_venue_instance.dining_venue

    dining_tables = DiningTable.objects.filter_dining_tables_by_venue(dining_venue_id=dining_venue_instance)

    # initialize & pre-populate forms
    dining_venue_form = DiningVenueForm(data=request.POST or None,
                                        user=request.user,
                                        instance=dining_venue_instance,
                                        )

    dining_table_formset = DiningTableFormset(request.POST or None,
                                              queryset=dining_tables,
                                              prefix='dining_table'
                                              )

    if request.POST:
        if dining_venue_form.is_valid():
            if dining_venue_form.has_changed():
                dining_venue = dining_venue_form.save(commit=False)
                dining_venue.dining_venue = user_address
                dining_venue.save()
        else:
            logger.info(f"'dining_venue_form' not validating: {json.dumps(dining_venue_form.errors)}")

        if dining_table_formset.is_valid():
            for dining_table_form in dining_table_formset:
                if dining_table_form.cleaned_data.get('DELETE'):
                    dining_table_form.instance.delete()

                elif dining_table_form.has_changed():
                    dining_table = dining_table_form.save(commit=False)
                    try:
                        logger.debug("3")
                        dining_table.dining_venue = dining_venue
                    except Exception as err:
                        logger.error(f"error update dining venue: {err}")
                        dining_table.dining_venue = dining_venue_instance
                    dining_table.save()
        else:
            logger.info(f"'dining_table_formset' not validating: {json.dumps(dining_table_formset.errors)}")

        return HttpResponse(
            status=204,
            headers={
                'hx-trigger': json.dumps({
                    "diningVenueChanged": None,
                    "showMessage": f"Dining venue '{dining_venue}' was successfully updated."
                })
            })

    context = {
        'dining_venue': dining_venue_instance,
        'dining_tables': dining_tables,
        'venue_form': dining_venue_form,
        'dining_table_formset': dining_table_formset
    }

    modal_context = {
        "modal_title": _(f'update venue & add dining tables'),
        "modal_form_url": "dining_table/dining_venue/dining_venue_and_table_form.html",
        "modal_size": "modal-content",
        "modal_footer_button_close": True,
        "modal_footer_button_edit": False,
        "modal_footer_save_button_submit": True,
        "target_edit": "#modal-placeholder-xl",
        "request_path": f"",  # absolute url, reverse not working (I think)
    }

    context.update(modal_context)

    return render(request, 'main/components/modal.html', context)


def delete_dining_venue(request, pk):
    dining_venue = DiningVenue.objects.get_dining_venue_by_id(dining_venue_id=pk)

    if request.method == "DELETE":
        if any([DiningVenue.objects.is_owner_of_dining_venue(dining_venue_id=dining_venue.id, user_id=request.user),
                request.user.is_admin,
                request.user.is_superuser]):
            dining_venue.delete()
        else:
            raise PermissionDenied()

        return HttpResponse(
            status=204,
            headers={
                'hx-trigger': json.dumps({
                    "diningVenueChanged": None,
                    "showMessage": f"Dining venue '{dining_venue}' was successfully deleted."
                })
            })


"""
Dining Table Views
"""
def list_dining_tables(request):
    pass


@login_required(login_url='login')
def create_dining_table(request):
    """
    todo: can be deleted?
    combine Menu, dining venue and add rule for dinner/events

    Todo: - add venue // - attach menu // - setup event rules

    implemented in urls.py
    """

    # filter onetoone parent: https://stackoverflow.com/questions/60436781/how-to-filter-children-by-parent-field

    User = get_user_model()
    current_user = User.objects.get(id=request.user.id)

    user_addresses = UserAddress.objects.filter_dining_table_addresses(user_id=current_user)
    dining_venues = DiningVenue.objects.filter_dining_venues_by_user(user_id=current_user)

    # Initialize forms
    dining_table_form = DiningTableForm(data=request.POST or None, user=current_user)

    if request.POST:
        if dining_table_form.is_valid():
            dining_table = dining_table_form.save(commit=False)
            dining_table.host = current_user
            dining_table.save()

            messages.success(request, _(f"excellent! your table is created! {dining_table}"))
        else:
            logger.error(f"[create_dining_table] form not validating: {json.dumps(dining_table_form.errors)}\nall DiningTables: {DiningTable.objects.all()}\ndata: {request.POST}\nuser: {current_user}")

    # populate context
    context = {'dining_table_form': dining_table_form,
               'user_addresses': user_addresses,
               'dining_venues': dining_venues}

    return render(request, 'dining_table/setup_dinner_nav.html', context)


@login_required(login_url='login')
def update_dining_table(request, pk):
    pass


@login_required(login_url='login')
def delete_dining_table(request, pk):
    pass


@login_required(login_url='login')
def add_table_to_venue(request):
    User = get_user_model()
    current_user = User.objects.get(id=request.user.id)

    dining_venues = DiningVenue.objects.filter_dining_venues_by_user(user_id=current_user)

    # populate forms
    dining_table_formset = DiningTableFormset(request.POST or None,
                                              queryset=DiningTable.objects.none(),
                                              prefix='dining_table')

    if request.POST:
        if all([dining_table_formset.is_valid()]):
            tmp_form = dining_table_formset[0].save(commit=False)
            dining_venue = tmp_form.dining_venue
            for position, dining_table_form in enumerate(dining_table_formset):
                dining_table = dining_table_form.save(commit=False)
                dining_table.dining_venue = dining_venue
                dining_table.save()
        else:
            logger.debug("not ok")

        return redirect('add-table')

    # populate context
    context = {'dining_venues': dining_venues,
               'dining_table_formset': dining_table_formset}

    return render(request, 'dining_table/create_dining_table.html', context)


@login_required(login_url='login')
def query_dining_venue(request):
    """
    htmx view to serve ajax get requests.
    """
    seat_count = DiningVenue.objects.count_all_seats(dining_venue_id=request.GET.get('select_dining_venue_form-dining_venue'))

    if seat_count in [None, 0, ""]:
        seat_count = 1

    form = SelectDiningVenueForm(data=None, user=request.user, initial={'seats': seat_count}, prefix='select_dining_venue_form')

    context = {
        'form': form
    }

    return render(request, "dining_table/dining_venue/set_dining_table_seat_count.html", context)
