"""
file: reservation/views.py
"""
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, logout
from django.contrib.auth.decorators import login_required
from django.contrib.contenttypes.models import ContentType
from django.contrib.sites.shortcuts import get_current_site
from django.core.exceptions import PermissionDenied
from django.core.mail import send_mail
from django.http import HttpResponse, HttpResponseRedirect
from urllib.parse import quote
from django.shortcuts import render, redirect, get_object_or_404
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.html import strip_tags
from django.utils.translation import gettext_lazy as _
from django.urls import reverse
from django.views.decorators.http import require_http_methods
from user.decorators.decorators import htmx_aware_login_required
import datetime
import inspect
import json
import logging


from main.src.secure_link import verify_token as token_is_valid, generate_secure_link

# Import Models
from dining_table.models import Seat
from dinner.models import Dinner, DinnerSchedule
from rating_system.models import Review
from reservation.models import Reservation, SeatReservation, ConfirmationStatus
from user_profile.models import UserAddress

# Import Forms
from reservation.forms import ReservationForm


logger = logging.getLogger(__name__)
FEE = settings.FEE
VAT = settings.VAT
User = get_user_model()


def reserve_seats(request, pk=None, reservation=None):
    """
    Helper function and nt a view !!!
    Reserve seats for a given reservation.

    request: request to retrieve the seat_reservation list of seat_id's
    pk: reservation id
    reservation: instance of a reservation
    """

    if not reservation:
        if pk:
            reservation = get_object_or_404(Reservation, pk=pk)
        else:
            logger.error(f"Provide 'pk' or 'Reservation': {pk}; {reservation}")
            raise ValueError("You need to provide a pk for reservation or an instance of 'Reservation'")

    lst_seat_reservation = request.POST.getlist('seat_reservation')
    logger.debug(f"Content of lst_seat_reservation: {lst_seat_reservation}")

    if len(lst_seat_reservation) > 0:
        # Sophisticated implementation with option to select a seat
        for seat in lst_seat_reservation:
            seat_nr = Seat.objects.get(id=seat)
            logger.info(f"Reserve seat: {seat_nr}, {seat}")
            SeatReservation.objects.create(reservation=reservation, seat=seat_nr, status='1')
            return True
    else:
        # Simple implementation without option to select individual seats
        seats_available = Reservation.objects.filter_seats_available_by_dinner_date(dinner=reservation.dinner.id,
                                                                                    date=reservation.date)

        if len(seats_available) < reservation.amount_guests:
            raise ValueError(f"The amount of guests of this reservation ({reservation.amount_guests}) exceeds the number of available seats ({len(seats_available)}; {seats_available})")
        elif len(seats_available) == 0:
            error_message = f"Unable to reserve seats! There are no seats available."
            logger.error(error_message)
            return False

        logger.debug(f"seats_available -> {seats_available}, {len(seats_available)} > {reservation.amount_guests}")
        for guest in range(reservation.amount_guests):
            try:
                SeatReservation.objects.create(reservation=reservation, seat=seats_available[guest], status='1')
                logger.info(f"Successfully reserved seats.")
            except IndexError as err:
                logger.error(f"IndexError -> {err}")
            except Exception as err:
                logger.error(f"Unknown error occured -> {err}")
        return True


@login_required(login_url='login')
def list_events_host(request):
    # initialize variables & instances
    current_user = User.objects.get(id=request.user.id)

    # Aggregating reservations by dinner and date
    reservations_aggregated = Reservation.objects.filter_events_by_host_and_confirmation_status(host=current_user, confirmation_status=[2])

    context = {
        'events': reservations_aggregated,
    }

    return render(request, 'reservation/partials/host_list_events_table.html', context)


def event_detail(request, pk, year, month, day):
    reservations = Reservation.objects.filter_reservations_by_dinner_date(dinner=pk, date=datetime.date(year, month, day)).exclude(confirmation_status=2).order_by('confirmation_status', 'date')

    context = {
        "reservations": reservations,
        "title": reservations
    }

    return render(request, 'reservation/host_event_detail.html', context)


@login_required(login_url='login')
def list_reservations_guest(request):
    current_user = User.objects.get(id=request.user.id)

    reservations_guest = Reservation.objects.filter_reservations_by_guest(guest=current_user)

    logger.debug(f"list_reservations_guest -> reservations_guest: {reservations_guest}")

    context = {
        'reservations': reservations_guest
    }

    return render(request, 'reservation/partials/reservation_listing_table.html', context)


@login_required(login_url='login')
def reservation_detail(request, pk):
    reservation = Reservation.objects.get_reservation_by_id(reservation_id=pk)
    dinner_schedule = DinnerSchedule.objects.get_schedule_from_reservation(reservation_instance=reservation)

    context = {
        "reservation": reservation,
        "dinner_schedule": dinner_schedule,
    }

    modal_context = {
        "modal_title": _(f'reservation detail'),
        "modal_form_url": "reservation/partials/reservation_detail_guest.html",
        "modal_size": "modal-content",
        "modal_footer_button_close": True,
        "modal_footer_button_edit": True,
        "modal_footer_save_button_submit": False,
        "target_edit": "#modal-placeholder",
        "request_path": reverse("update-reservation", args=reservation.id),
    }

    context.update(modal_context)

    return render(request, 'main/components/modal.html', context)


@htmx_aware_login_required(mode="modal")
def create_reservation(request, pk):
    """
    todo: way forward
    bugfix: don't overbook
    2 pick table & seats
    3 show avatar of reserved seats guest

    INFO: In case calendar widget falls back to 1929, check the format in the javascript. format: 'dd.mm.yyyy', in the
    initialization needs to match the "value" attributes format on the input field.
    """

    # 1) Auth gate: HTMX => show login modal; non-HTMX => redirect to login
    if not request.user.is_authenticated:
        login_url = reverse('login')
        next_url = quote(request.get_full_path())

        if request.headers.get('HX-Request'):
            # Render your login form inside the same modal shell you already use
            context = {
                "modal_title": _("Sign in to reserve"),
                "modal_form_url": "user/partials/_login.html",
                "modal_size": "modal-content",
                "modal_form_id": "modal-login-form",
                "modal_footer_button_close": True,
                "modal_footer_button_edit": False,
                "modal_footer_save_button_submit": True,
                "target_edit": "",
                "login_action": f"{login_url}?next={next_url}",
            }
            return render(request, 'main/components/modal.html', context, status=200)

    # initialize variables & instances
    current_user = User.objects.get(id=request.user.id)
    user_address = UserAddress.objects.get_home_address(user_id=current_user.id)

    required_attributes = {
        "user description": current_user.userprofile.description,
        "gender": current_user.userprofile.gender,
        "profile picture": current_user.userprofile.pic_1x1,
        "birthdate": current_user.userprofile.birthdate,
        #"home address": user_address
    }

    if not all(list(required_attributes.values())):
        # check if current user has provided sufficient information and let him fill in the necessairy data
        # todo: add picture validation
        # todo: instead of relying on htmx I can use redirect next attribute

        return redirect("update-user-profile")

    dinner = Dinner.objects.get_dinner_by_id(dinner_id=pk)

    # filter the blocked dates and the selected date for pickadate.js widget
    dict_dinner_schedule = dinner.blocked_and_next_date
    blocked_dates = dict_dinner_schedule.get('blocked_dates')
    date_select = dict_dinner_schedule.get('date_select')

    # initialize forms
    reservation_form = ReservationForm(request.POST or None,
                                       initial={'dinner': dinner,
                                                'date': date_select,
                                                'request': request,
                                                },
                                       )

    if request.POST:
        if current_user == dinner.host:
            # Host cannot make reservation for himself
            # todo: handle nicely
            raise PermissionDenied()

        if reservation_form.is_valid():
            reservation = reservation_form.save(commit=False)

            dinner_schedule = DinnerSchedule.objects.get_schedule_by_dinner_and_weekday(dinner_id=dinner, weekday=reservation.date.isoweekday())
            reservation.guest = current_user
            reservation.dinner = dinner
            reservation.from_hour = dinner_schedule.from_hour
            reservation.to_hour = dinner_schedule.to_hour

            reservation.net_price = 15.0  # todo: get sum of ordered menus
            reservation.nomad_fee = reservation.net_price * FEE['NOMAD_FEE_STANDARD']
            reservation.vat = reservation.net_price * VAT['VAT_STANDARD']

            reservation.save()
            send_reservation_email_host(instance=reservation, request=request)  # send email to host for confirmation/decline
            send_guest_confirmation_email(instance=reservation, request=request)  # send confirmation email to guest

            return HttpResponse(
                status=204,
                headers={
                    'hx-trigger': json.dumps({
                        "seatReserved": None,
                        "showMessage": f"Reservation was done for '{reservation.dinner.name}'. You will receive an email shortly."
                    })
                })

    context = {
        'reservation_form': reservation_form,
        'blocked_dates': blocked_dates,
        'dinner': dinner,
    }

    logger.debug(f"create_reservation -> context: {context}")

    modal_context = {
        "modal_title": _(f'make reservation'),
        'modal_form_url': "reservation/partials/reservation_form.html",
        "modal_size": "modal-content",
        "modal_form_id": "modal-reservation-form",
        "modal_footer_button_close": True,
        "modal_footer_button_edit": False,
        "modal_footer_save_button_submit": True,
        "target_edit": "",
    }

    context.update(modal_context)

    return render(request, 'main/components/modal.html', context)


@login_required(login_url='login')
def update_reservation(request, pk):

    # initialize variables & instances
    current_user = User.objects.get(id=request.user.id)
    reservation = Reservation.objects.get_reservation_by_id(reservation_id=pk)
    dinner = reservation.dinner
    schedule = DinnerSchedule.objects.get_schedule_by_dinner_and_weekday(dinner_id=dinner.id, weekday=reservation.date.weekday())

    today = datetime.date.today()

    # initialize forms
    reservation_form = ReservationForm(request.POST or None,
                                       instance=reservation,
                                       )

    # Add a flag to indicate if a reservation can be reviewed
    reservation.can_review = (
            reservation.date < timezone.now().date() and
            not Review.objects.filter(
                reviewed_content_type=ContentType.objects.get_for_model(reservation),
                reviewed_object_id=reservation.pk,
            ).exists()
    )

    if request.POST:
        # Host cannot make reservation for himself
        if current_user == dinner.host:
            raise PermissionDenied()

        if reservation_form.is_valid():
            reservation = reservation_form.save(commit=False)

            reservation.net_price = 15.0  # todo: get sum of ordered menus
            reservation.nomad_fee = reservation.net_price * FEE['NOMAD_FEE_STANDARD']
            reservation.vat = reservation.net_price * VAT['VAT_STANDARD']

            reservation.save()
            reservation_form.save_m2m()

            for seat in request.POST.getlist('seat_reservation'):
                seat_nr = Seat.objects.get(id=seat)
                logger.info(f"Reserve seat: {seat_nr}, {seat}")
                SeatReservation.objects.create(reservation=reservation, seat=seat_nr, status='1')

            messages.success(request, _("your seat is reserved"))

            return redirect('home')

        else:
            logger.info(f'Error in reservation_form: {reservation_form.errors}')

    context = {
        'reservation_form': reservation_form,
        'dinner': dinner,
        'schedule': schedule,
    }

    return render(request, 'reservation/guest_event_detail.html', context)


@login_required(login_url='login')
@require_http_methods('DELETE')
def delete_reservation(request, pk):
    reservation = Reservation.objects.get_reservation_by_id(reservation_id=pk)

    if request.method == 'DELETE':
        if any(
                [request.user.is_superuser,
                 request.user.is_admin]
        ):
            reservation.delete()
        else:
            raise PermissionDenied()


@login_required(login_url='login')
def confirm_reservation(request):
    """
    View to confirm reservation from email link.
    """
    token = request.GET.get("token", "")
    max_age = settings.TOKEN_EXPIRY

    pk = token_is_valid(token, max_age)

    reservation = get_object_or_404(Reservation, id=pk)
    reservation_form = ReservationForm(request.POST or None, instance=reservation)

    if pk:
        if not reservation.dinner.host == request.user:
            # only host/owner can confirm the reservation
            logout(request)
            return redirect(f'{reverse("login")}?next={request.path}?token={token}')

        if reservation.confirmation_status in [ConfirmationStatus.CONFIRMED, ConfirmationStatus.DECLINED]:
            # check, if reservation has not been CONFIRMED or DECLINED
            return HttpResponseRedirect(
                reverse('dining-room-control-center'),
                status=302,
                headers={
                    'hx-trigger': json.dumps(
                        {"reservationAlreadyConfirmed": None,
                         "showMessage": f"This reservation request was already edited. No action is needed."}
                    )}
            )

        if request.POST:
            if request.POST.get("confirmation_status") == ConfirmationStatus.CONFIRMED:
                reservation.confirmation_status = request.POST.get("confirmation_status")
                try:
                    reservation.save()
                    # todo: create success page redirect
                    send_guest_confirmation_email(instance=reservation, request=request)
                    return redirect('home')
                except ValueError as err:
                    # todo: create template, that it has already been confirmed
                    logger.info(f"Saving reservation instance failed: {err}")

        context = {
            "reservation_form": reservation_form
        }

        return render(request, 'reservation/confirm_reservation.html', context)
    else:
        return render(request, "bad_request.html", context={})


@login_required(login_url='login')
def hx_confirm_reservation(request, pk):
    reservation = Reservation.objects.get_reservation_by_id(reservation_id=pk)

    if request.POST:

        try:
            confirmation = int(request.POST.get('value', None))
        except (TypeError, ValueError) as err:
            logger.error(f"Invalid confirmation status: {err}")
            return HttpResponse(
                status=400,
                headers={
                    'hx-trigger': json.dumps({
                        "showMessage": "Invalid confirmation status."
                    })
                })

        # Attempt to reserve seats and validate success
        if confirmation == ConfirmationStatus.CONFIRMED:
            seats_reserved = reserve_seats(request, reservation=reservation)
            logger.debug(f"Seats reserved: {seats_reserved}")
            if seats_reserved:
                reservation.confirmation_status = confirmation
                reservation.save()
                send_guest_confirmation_email(instance=reservation, request=request)
            else:
                logger.error(f"Error while reserving seats for reservation id {pk}")
                return HttpResponse(
                    status=400,
                    headers={
                        'hx-trigger': json.dumps({
                            "showMessage": "There was an error while reserving seats. Please try again."
                        })
                    })
        elif confirmation == ConfirmationStatus.DECLINED:
            reservation.confirmation_status = confirmation
            reservation.save()
            send_guest_confirmation_email(instance=reservation, request=request)

        try:
            result = dict(ConfirmationStatus.choices)[confirmation]
        except KeyError as err:
            logger.info(f"KeyError occurred: {err}, {dict(ConfirmationStatus.choices)}, {confirmation}")
        except Exception as err:
            logger.error(f"Unexpected error: {err}")

        return HttpResponse(
            status=204,
            headers={
                'hx-trigger': json.dumps({
                    "reservationUpdated": None,
                    "reservationConfirmed": None,
                    "showMessage": f"Reservation was successfully '{result}'. You will receive an email shortly."
                })
            })

    context = {
        "reservation": reservation,
    }

    modal_context = {
        'modal_title': _("Confirm Reservation"),
        'modal_form_url': "reservation/partials/reservation_detail_host.html",
        'modal_body_content': '',
        'modal_size': "modal-content",
        'modal_footer_save_button_submit': False,
        "modal_footer_button_close": False,
        "modal_footer_button_close_and_save": False,  # close and fire js event
        "modal_footer_button_edit": False,
        "modal_footer_button_confirm_decline": True,
        "modal_script": [],
        "modal_formprefix": None,
        "modal_save_button_classes": "",
        "target_edit": "#modal-placeholder",
        "request_path": reverse('hx-confirm-reservation', args=[reservation.id]),  # absolute url, reverse not working (I think)
    }

    context.update(modal_context)

    return render(request, 'main/components/modal.html', context)


"""
Confirmation E-Mails after creating the reservation
"""
def send_reservation_email_host(instance, request=None):
    """
    Send email to the host for confirmation or decline the reservatin request
    """
    context = {'reservation': instance,
               'domain': get_current_site(request).domain,
               'protocol': 'https' if request.is_secure() and settings.ENVIRONMENT != 'dev' else 'http',
               'secure_link': generate_secure_link(pk=instance.pk, view_name='confirm-reservation'),
               }

    host_email_subject = "Yay... Someone wants to join your event"
    host_email_message = render_to_string('reservation/email/host_notification_email.html', context=context)
    host_email_message_plain = strip_tags(host_email_message)  # Strip HTML tags for plain text version
    send_mail(
        host_email_subject,
        host_email_message_plain,
        f'settings.DEFAULT_FROM_EMAIL',  # Replace with your email
        [instance.dinner.host.email],  # to_email
        [f'settings.DEFAULT_FROM_EMAIL'],  # bcc_email
        html_message=host_email_message
    )


def send_guest_confirmation_email(instance, request=None):
    # todo: edit confirmation e-mail to guest and host
    reservation = instance

    context = {'reservation': instance,
               'domain': get_current_site(request).domain,
               'protocol': 'https' if request.is_secure() and settings.ENVIRONMENT != 'dev' else 'http',
               }

    if int(reservation.confirmation_status) == int(ConfirmationStatus.PENDING):  # Change 'confirmed' to your confirmed reservation status
        # Email to the guest upon reservation confirmation
        guest_email_subject = "Thank you for your reservation request"
        guest_email_message = render_to_string('reservation/email/guest_reservation_request_email.html', context)

    elif int(reservation.confirmation_status) == int(ConfirmationStatus.CONFIRMED):  # Change 'confirmed' to your confirmed reservation status
        # Email to the guest upon reservation confirmation
        guest_email_subject = "Reservation confirmed :-)"
        guest_email_message = render_to_string('reservation/email/guest_confirmation_email.html', context)

    elif int(reservation.confirmation_status) == int(ConfirmationStatus.DECLINED):
        # todo: send sad email
        # todo: add reason for decline
        guest_email_subject = "Reservation Declined :-("
        guest_email_message = render_to_string('reservation/email/guest_decline_email.html', context)

    guest_email_message_plain = strip_tags(guest_email_message)  # Strip HTML tags for plain text version

    send_mail(
        guest_email_subject,
        guest_email_message_plain,
        f'settings.DEFAULT_FROM_EMAIL',  # Replace with your email
        [instance.guest.email],  # Replace with guest's email field in your model
        [f'settings.DEFAULT_FROM_EMAIL'],
        html_message=guest_email_message
    )


"""
HTMX Views
"""
def filter_seats_by_selected_date(request):
    """
    returns partial html with available seats on selected date
    """
    # instantiate seat on date selection
    selected_date = datetime.datetime.strptime(request.GET.get('selected_date'), "%Y-%m-%d").date()
    dinner = request.GET.get('dinner')
    amount_guests = request.GET.get('guests')

    reservation_form = ReservationForm(context={"selected_date": selected_date,
                                                "amount_guests": amount_guests,
                                                "dinner": dinner,
                                                })

    return HttpResponse(reservation_form['seat_reservation'])


def hx_list_reservation(request, pk, year, month, day):
    reservations = Reservation.objects.filter_reservations_by_dinner_date(dinner=pk, date=datetime.date(year, month, day)).exclude(confirmation_status=2).order_by('confirmation_status', 'date')

    context = {
        "reservations": reservations,
        "title": reservations
    }

    return render(request, 'reservation/partials/reservation_list.html', context)


def hx_update_event_detail(request, pk, year, month, day):
    reservations = Reservation.objects.filter_reservations_by_dinner_date(dinner=pk, date=datetime.date(year, month, day)).exclude(confirmation_status=2).order_by('confirmation_status', 'date')

    context = {
        "reservations": reservations,
        "title": reservations
    }

    return render(request, 'reservation/partials/_host_event_detail.html', context)
