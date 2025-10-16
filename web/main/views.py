import json
import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.gis.db.models.functions import AsGeoJSON
from django.core.mail import EmailMessage, BadHeaderError
from django.http import HttpResponseForbidden
from django.shortcuts import render, redirect, HttpResponse, HttpResponseRedirect
from django.template.loader import render_to_string
from django.utils.translation import gettext_lazy as _
from django.urls import reverse

from main.src.geocoding import randomize_latlng
from main.src.recaptcha import assessment as recaptcha_assessment
from main.src.recaptcha import autenticate as google_authenticate

# import models
from blog.models import BlogPost
from dining_table.models import DiningVenue
from dinner.models import Dinner
from courses.models import Course
from main.models.user_activity import UserActivity
from menus.models import Menu
from user_profile.models.user_addresses import UserAddress

# import forms
from main.forms import ContactForm

logger = logging.getLogger(__name__)
User = get_user_model()

"""
home & cockpit views
"""
# views.py

fn_in_a_nutshell = [
    {"title": _("Discover our offerings"), "icon": "search", "description": _("Discover our offerings")},
    {"title": _("Create an account"), "icon": "person-plus", "description": _("Create an account")},
    {"title": _("Share user information"), "icon": "person-lines-fill", "description": _("Share some user information")},
    {"title": _("Make a reservation"), "icon": "calendar2-check", "description": _("Make a reservation")},
    {"title": _("Connect and socialize"), "icon": "people", "description": _("Connect with locals, dine with company and socialize")},
    {"title": _("Enjoy unforgettable moments"), "icon": "emoji-heart-eyes", "description": _("Enjoy unforgettable moments")},
]

homepage_titles = [
    _("host memorable dining experiences"),
    _("local dining, global socializing"),
]


def _user_can_host(user) -> bool:
    return any([user.is_admin, user.is_superuser, user.is_staff, user.has_perm("main.host")])


def set_user_mode(request, mode: str):
    mode = mode.lower()
    allowed = {"guest"}
    if _user_can_host(request.user):
        allowed.add("host")
    if mode not in allowed:
        return HttpResponseForbidden("Not allowed")

    request.session["ui_mode"] = mode

    # HTMX: return fresh sidebar; normal: redirect back
    if request.headers.get("HX-Request") == "true":
        return render(request, "partials/sidebar.html")  # UI_MODE comes from context processor
    next_url = request.GET.get("next") or request.META.get("HTTP_REFERER") or reverse("cockpit")
    return redirect(next_url)


def verify_captcha(request, recaptcha_action):
    """
    Verifies the Google reCAPTCHA response.
    Returns True if the score meets the required threshold, False otherwise.
    """
    if settings.DISABLE_RECAPTCHA:
        logger.info(f"RECAPTCHA is disabled using the 'DISABLE_RECAPTCHA' environment variable")
        return True

    if settings.ENVIRONMENT not in ["test", "prod"] and settings.DISABLE_RECAPTCHA:
        # Captcha is not used in non-test/prod environments
        logger.info(f"verify_captcha: Bypassing reCaptcha in development. ENVIRONMENT: {settings.ENVIRONMENT}; DISABLE_RECAPTCHA: {settings.DISABLE_RECAPTCHA}")
        return True

    response_token = request.POST.get("g-recaptcha-response", None)
    if not response_token:
        logger.warning(f"verify_captcha: no response_token in POST request")
        return False

    # Authenticate with Google reCAPTCHA
    google_authenticate.authenticate_implicit_with_adc(project_id=settings.RECAPTCHA_PROJECT_ID)
    assessment = recaptcha_assessment.create_assessment(
        project_id=settings.RECAPTCHA_PROJECT_ID,
        recaptcha_key=settings.RECAPTCHA_SITE_KEY,
        token=response_token,
        recaptcha_action=recaptcha_action
    )

    logger.debug(f"Assessment score => {assessment.risk_analysis.score} / Threshold => {settings.RECAPTCHA_REQUIRED_SCORE}")
    logger.info(f"verify_captcha: result of assessment is above threshold: {assessment.risk_analysis.score >= settings.RECAPTCHA_REQUIRED_SCORE}")

    return assessment.risk_analysis.score >= settings.RECAPTCHA_REQUIRED_SCORE


def home(request):
    """
    Main landing page (aka Homepage)
    """

    dinners = Dinner.objects.filter_active_dinners()

    dinners_json = Dinner.objects.filter_active_dinners().select_related(
        'dining_venue__dining_venue__geolocation'
    ).annotate(
        geom_json=AsGeoJSON('dining_venue__dining_venue__geolocation__geom')
    ).values(
        'id', 'name', 'geom_json'
    )

    popup_dinners = []
    RADIUS_METERS = 700

    # Convert UUIDs to strings
    for dinner in dinners_json:
        dinner['id'] = str(dinner['id'])
        coords = json.loads(dinner['geom_json'])['coordinates']

        lng, lat = coords[0], coords[1]

        rand_lat, rand_long = randomize_latlng(lat, lng, RADIUS_METERS)

        dinner_obj = Dinner.objects.get(pk=dinner['id'])

        rendered_html = render_to_string(
            'dinner/partials/dinner_listing.html',
            {
                'dinner': dinner_obj,
                'images': dinner_obj.all_images,
                'image': dinner_obj.dining_menu.first().menupicture_set.first() if dinner_obj.dining_menu.exists() else None,
            }
        )
        popup_dinners.append({
            'id': str(dinner['id']),
            'name': dinner['name'],
            'lat': rand_lat,
            'lng': rand_long,
            'popup_html': rendered_html,
        })

    dinner_schedule = None # todo: implement schedule query from dinner
    blog_posts = BlogPost.objects.all().filter(status=1)

    meta_description = "Homemade, delicious food and good company - that's what Food Nomad is about. Book your seat in one of our peer-to-peer restaurants!"
    author = User.objects.filter(email="a.nagy@gmx.ch").first()
    if not author:
        author = User.objects.order_by('id').first()
    tags = "UnityThroughCuisine, DineAndUnite, FoodieConnections, FooodNomad, TasteOfTogetherness, DiningHub, SocialClub, NeverEatAlone, PeerToPeerRestaurant"

    context = {
        'title': homepage_titles[1],
        'dinners': dinners,
        'dinners_json': json.dumps(list(popup_dinners)),
        'dinner_schedule': dinner_schedule,
        'blog_posts': blog_posts,
        'meta_description': meta_description,
        'author': author,
        'tags': tags,
    }

    user_activity = UserActivity.objects.save_user_activity(request, obj=None)

    return render(request, 'main/home.html', context)


"""
Host Cockpit Views
"""
@login_required(login_url='login')
def host_cockpit(request):
    """
    host control center aka cockpit

    implemented in urls.py
    """

    User = get_user_model()
    current_user = User.objects.get(id=request.user.id)

    dinners = Dinner.objects.filter_dinner_by_user(user=current_user)

    context = {
        'dinners': dinners,
    }

    return render(request, 'main/host/host_cockpit.html', context)


@login_required(login_url='login')
def dining_room_control_center(request):
    """
    control center aka cockpit
    """

    User = get_user_model()
    current_user = User.objects.get(id=request.user.id)

    context = {
        'title': _("dining room cockpit")
    }

    return render(request, 'main/host/_dining_room_control_center.html', context)


def manage_all(request):
    user = get_user_model()
    current_user = user.objects.get(id=request.user.id)

    context = {'dinners': Dinner.objects.filter(host=current_user),
               'addresses': UserAddress.objects.filter_dining_table_addresses(user_id=current_user),
               'venues': DiningVenue.objects.filter_dining_venues_by_user(user_id=current_user),
               'menus': Menu.objects.filter_by_creator(user_id=current_user),
               'courses': Course.objects.filter_by_creator(creator=current_user)
               }

    return render(request, 'main/host/partials/manage_all.html', context)


def manage_creations(request):
    user = get_user_model()
    current_user = user.objects.get(id=request.user.id)

    context = {'dinners': Dinner.objects.filter(host=current_user),
               'menus': Menu.objects.filter_by_creator(user_id=current_user),
               'courses': Course.objects.filter_by_creator(creator=current_user)
               }

    return render(request, 'main/host/partials/manage_creations.html', context)


def manage_venues(request):
    user = get_user_model()
    current_user = user.objects.get(id=request.user.id)

    addresses = UserAddress.objects.filter_dining_table_addresses(user_id=current_user)
    venues = DiningVenue.objects.filter_dining_venues_by_user(user_id=current_user)

    context = {
        'addresses': addresses,
        'venues': venues,
    }

    return render(request, 'main/host/partials/manage_venues.html', context)


"""
Legal, about and contact views
"""
def disclaimer(request):
    pass


def privacy(request):
    context = {
        'title': _("privacy statement"),
    }

    return render(request, 'main/privacy.html', context)


def about(request):
    context = {
        'title': _("about us"),
        'steps': fn_in_a_nutshell,
    }
    return render(request, 'main/about.html', context)


def contact(request):
    contact_form = ContactForm(request.POST or None)
    context = {
        'contact_form': contact_form,
        'title': _("contact form"),
        'recaptcha_site_key': settings.RECAPTCHA_SITE_KEY,
        'recaptcha_action': 'contact_form',
        'form_id': 'contact-form',
    }

    if request.POST:
        response_token = request.POST.get("g-recaptcha-response")
        if contact_form.is_valid():
            # authenticate for recaptcha assessment
            google_authenticate.authenticate_implicit_with_adc(project_id=settings.RECAPTCHA_PROJECT_ID)

            # verify reCaptcha assessment
            assessment = recaptcha_assessment.create_assessment(
                project_id=settings.RECAPTCHA_PROJECT_ID,
                recaptcha_key=settings.RECAPTCHA_SITE_KEY,
                token=response_token,
                recaptcha_action=context['recaptcha_action']
            )

            if assessment.risk_analysis.score >= settings.RECAPTCHA_REQUIRED_SCORE:
                # user probably human
                subject = contact_form.cleaned_data["subject"]
                first_name = contact_form.cleaned_data["first_name"]
                last_name = contact_form.cleaned_data["last_name"]
                from_email = contact_form.cleaned_data["from_email"]
                message = f"{first_name} {last_name} ({from_email}) contacted food nomad by email: \n\n\n{contact_form.cleaned_data['message']}"

                try:
                    email = EmailMessage(
                        subject=subject,
                        body=message,
                        from_email=f"{settings.DEFAULT_FROM_EMAIL}",
                        to=[f"{settings.DEFAULT_FROM_EMAIL}"],
                        reply_to=[from_email],
                        headers={"Message-ID": "foo"}
                    )

                    email.send()

                    messages.success(request, _(f"Thank you! Your email '{subject}' was successfully sent."))

                    return redirect(reverse('home'))

                except BadHeaderError:
                    return HttpResponse("Invalid header found.")

            else:
                # user probably bot and redirected
                return redirect('recaptcha-spam-bot')

    return render(request, 'main/contact/contact.html', context)


def contact_success(request):
    pass


def cookie_consent(request):
    """
    source: https://termly.io/resources/templates/cookie-policy-template/
    """

    return render(request, 'main/cookie_consent/cookie_consent_basic_modal.html')
    #return render(request, 'main/cookie_consent/cookie_consent_popup.html')


"""
reCaptcha, Spam, etc.
"""
def recaptcha_spam_bot(request):
    return HttpResponseRedirect(
        reverse('home'),
        status=302,  # 204 -> no redirect; 302 -> redirect
        headers={
            'hx-trigger': json.dumps(
                {
                    "showMessage": f"An error occurred."}
            )}
    )


"""
Status pages
"""
def success_page(request):
    title = request.GET.get('title', None)
    message = request.GET.get('message', None)
    image_url = request.GET.get('image_url', None)
    redirect_url = request.GET.get('redirect_url', None)

    context = {
        'title': title,
        'message': message,
        'image_url': image_url,
        'redirect_url': redirect_url
    }
    return render(request, 'main/status_pages/success.html', context)
