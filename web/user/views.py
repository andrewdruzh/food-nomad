import datetime
import json
import logging

from defender.decorators import watch_login
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, logout, login, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import PasswordResetView
from django.contrib.sites.shortcuts import get_current_site
from django.core.cache import cache
from django.core.mail import EmailMessage
from django.shortcuts import render, redirect, HttpResponseRedirect, reverse
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST
from main.views import verify_captcha
from user.token import account_activation_token
from user.forms import CustomUserCreationForm, AccountAuthenticationForm

logger = logging.getLogger(__name__)
User = get_user_model()

"""
Sources:
Web: https://www.csestack.org/django-sign-up-registration-form/
YouTube: CodingWithMitch -> Custom User Registration Django (AbstractBaseUser and UserCreationForm)
"""
def register_user(request):
    """
    Handles user registration (sign-up page).
    """
    if not request.user.is_anonymous:
        # Notify the user to log out before creating a new account
        messages.warning(request, _("You need to log out before registering a new account."))
        return redirect('home')

    # Initialize form and context
    registration_form = CustomUserCreationForm(request.POST or None)
    context = {
        'title': _("register"),
        'registration_form': registration_form,
        'recaptcha_site_key': settings.RECAPTCHA_SITE_KEY,
        'recaptcha_action': 'register_user',
        'form_id': 'registration-form',
    }

    if request.method == 'POST':
        if registration_form.is_valid():
            # Verify captcha
            if not verify_captcha(request, recaptcha_action='register_user'):
                # Likely a bot; redirect to spam bot page
                return redirect('recaptcha-spam-bot')

            # Create a new user if captcha is passed or not required
            new_user = registration_form.save(commit=False)
            new_user.is_active = False
            new_user.save()

            # Trigger email verification
            verify_email_address(request, new_user, registration_form.cleaned_data.get('email'))

            # Notify user of successful registration
            messages.success(
                request,
                _(f'Account created for {new_user.full_name}! To activate this account, please verify your email address.')
            )

            return redirect('home')

    return render(request, 'user/register.html', context)


def verify_email_address(request, user, to_email):
    """
    send an email with verification token.
    """
    cooldown_key = f"resend_verification_{user.email}"
    cooldown_seconds = 300  # 5 minutes

    if cache.get(cooldown_key):
        messages.warning(request, _(f"You can only resend the verification email every {int(cooldown_seconds/60)} minutes."))
        return redirect('login')

    mail_subject = _('Verify Your Email Address')
    message = render_to_string('user/email/register_verify_email_address.html', {
        'user': user.full_name,
        'domain': get_current_site(request).domain,
        'uid': urlsafe_base64_encode(force_bytes(user.pk)),
        'token': account_activation_token.make_token(user),
        'protocol': 'https' if request.is_secure() and settings.ENVIRONMENT != 'dev' else 'http',
    })
    email = EmailMessage(mail_subject, message, from_email=f'settings.DEFAULT_FROM_EMAIL', to=[to_email])

    if email.send():
        messages.success(request, f"To complete registration, please use the activation link, which was sent to '{to_email}'")

        # set a cooldown on sending new verification e-mails
        cache.set(cooldown_key, True, timeout=cooldown_seconds)
    else:
        messages.error(request,
                       f"An error occurred while sending a confirmation email to {to_email}."
                       f"Please, check if the email address is correct."
                       )


@require_POST
def resend_verification_email(request):
    email = request.POST.get("email")

    try:
        user = User.objects.get(email=email, is_active=False)
        verify_email_address(request, user, email)

        messages.success(request, _("Verification email resent. Please check your inbox or spam."))
        return redirect('login')
    except User.DoesNotExist:
        messages.error(request, _("No inactive account with that email exists."))


def activate_email_address(request, uidb64, token):
    """
    Complete registration and Activate user account after link has been opened.
    """

    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user and account_activation_token.check_token(user, token):
        user.is_active = True
        user.userprofile.email_verified_at = datetime.datetime.now()
        user.save()

        messages.success(request, 'Thank you for your email confirmation. Now you can login your account.')
        return redirect('login')
    else:
        messages.error(request, 'Activation link is invalid!')

    return redirect('home')


@watch_login()
def login_user(request):

    if request.user.is_authenticated:
        return HttpResponseRedirect(
            reverse('home'),
            status=302,
            headers={
                'hx-trigger': json.dumps(
                    {"showMessage": "User is already logged in."}
                )
            }
        )

    # Initialize form and context
    login_form = AccountAuthenticationForm(request.POST or None)

    if request.method == 'POST':
        logger.debug(f"login_user: Received POST request")
        if login_form.is_valid():
            logger.debug(f"login_user: login_form is valid")
            # Verify captcha
            if not verify_captcha(request, recaptcha_action='login_user'):
                # Likely a bot; redirect to spam bot page
                return redirect('recaptcha-spam-bot')

            # Proceed with normal login flow
            email = request.POST.get('email')
            password = request.POST.get('password')
            authenticate_user = authenticate(email=email, password=password)

            logger.debug(f"login_user: Authenticate user: {authenticate_user}, is active: {authenticate_user.is_active}")

            if authenticate_user:
                login(request, authenticate_user)

                # Extend session timeout if "Remember Me" is selected
                if login_form.cleaned_data.get('remember_me'):
                    request.session.set_expiry(settings.REMEMBER_ME)

                return redirect(request.GET.get('next', 'home'))

        else:
            # Authentication fails if credentials are wrong or user is inactive
            # Check here if user is inactive and e-mail has to be verified
            email = request.POST.get('email')
            user = User.objects.filter(email=email).first()
            if user and not user.is_active:
                logger.debug(f"login_user: User is inactive -> redirecting")
                # Show info and provide a way to resend the verification email
                context = {
                    'title': _("login"),
                    'login_form': login_form,
                    'recaptcha_site_key': settings.RECAPTCHA_SITE_KEY,
                    'recaptcha_action': 'login_user',
                    'form_id': 'login-form',
                    'inactive_user': user
                }

                """
                messages.info(
                    request,
                    _("Your e-mail address is not verified. Click below to resend the verification email.")
                )
                """
                return render(request, 'user/login.html', context)
            logger.debug(f"login form not valid: {json.dumps(login_form.errors)}")

    context = {
        'title': _("login"),
        'login_form': login_form,
        'recaptcha_site_key': settings.RECAPTCHA_SITE_KEY,
        'recaptcha_action': 'login_user',
        'form_id': 'login-form',
    }

    return render(request, 'user/login.html', context)


class CustomPasswordResetView(PasswordResetView):

    def get(self, request, *args, **kwargs):
        data = {
            'recaptcha_site_key': settings.RECAPTCHA_SITE_KEY,
            'recaptcha_action': 'reset_password',
            'form_id': 'password-reset-form',
        }
        context = self.get_context_data(**data)

        return self.render_to_response(context)

    def post(self, request, *args, **kwargs):
        form = self.get_form()

        # Begin reCAPTCHA validation
        if not verify_captcha(request, recaptcha_action='reset_password'):
            # Redirect to bot warning page
            messages.error(request, 'Suspicious activity detected. Please try again.')
            return redirect('recaptcha-spam-bot')  # Consider returning an HTTP 403 response instead.

        if form.is_valid():
            # Process valid forms
            messages.success(request, _('Password reset email sent successfully.'))
            return self.form_valid(form)

        # Handle invalid form
        messages.error(request, _('Failed to reset password. Please correct the errors and try again.'))
        return self.form_invalid(form)


def failed_login_lockout(request):

    return render(request, 'user/login-max-failed-attempt.html')


@login_required(login_url='login')
def logout_user(request):
    logout(request)

    return redirect('home')


@login_required(login_url='login')
def delete_user(request, pk):
    user_instance = User.objects.get(id=pk)
    user_instance.delete()

    return redirect('home')
