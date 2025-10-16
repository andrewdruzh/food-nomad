from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core.cache import cache
from django.db.models import F
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.core.exceptions import ValidationError
import json
import logging
from statistics import mean
from django.core.exceptions import ObjectDoesNotExist

from ipware import get_client_ip

from rating_system import utils as reviews_utils
from rating_system.models import Review, AverageRating
from rating_system.forms import get_review_formsets

logger = logging.getLogger(__name__)


def get_content_type(reviewed_content_type):
    """
    retrieves content type from string -> '[app] | [model]', '[app].[model]' or '[model]'
    """
    if reviewed_content_type:
        assert isinstance(reviewed_content_type, str), f"'reviewed_content_type' should be of type str(). {type(reviewed_content_type)} was provided instead"
    else:
        raise ValueError(f"Please provide a valid 'reviewed_content_type'")

    if "|" in reviewed_content_type:
        class_name, app_label = reviewed_content_type.split("|")
    elif "." in reviewed_content_type:
        class_name, app_label = reviewed_content_type.split(".")
    else:
        return ContentType.objects.get(model=reviewed_content_type.lower())

    try:
        return ContentType.objects.get(model=class_name.strip().lower(), app_label=app_label.strip().lower())
    except ContentType.DoesNotExist as err:
        logger.error(f"Error occurred -> {err}: {reviewed_content_type}")
        raise ValidationError(f"Content type '{reviewed_content_type}' does not exist.")


def validate_request_params(content_type_names, object_ids, role):
    """
    checks that amount content types and object ids match
    checks that role ('guest' or 'host') is defined on User ContentType
    """
    if len(content_type_names) != len(object_ids):
        raise ValidationError(f"The number of content types ({len(content_type_names)}) and object IDs ({len(object_ids)}) must match.")
    if 'user' in content_type_names and not role:
        raise ValidationError("The role parameter must be present if 'user' content type is included.")


def get_content_objects(content_type_names, object_ids):
    content_types = []
    content_objects = []

    for ct_name in content_type_names:
        try:
            content_type = ContentType.objects.get(model=ct_name.lower())
            content_types.append(content_type)
        except ContentType.DoesNotExist:
            raise ValidationError(f"Content type '{ct_name}' does not exist.")

    for content_type, object_id in zip(content_types, object_ids):
        model_class = content_type.model_class()
        try:
            content_object = model_class.objects.get(pk=object_id)
            content_objects.append((content_type, content_object))
        except model_class.DoesNotExist:
            raise ValidationError(f"Object with ID '{object_id}' does not exist for content type '{content_type.name}'.")

    return content_objects


def save_review(formsets, reviewed_content_type, reviewed_object_id, user, client_ip):
    avg_ratings_updates = []

    for numeric_formset, textual_formset, content_object, content_type in formsets:
        review, created = Review.objects.get_or_create(
            content_type=content_type,
            object_id=content_object.pk,
            reviewed_content_type=reviewed_content_type,
            reviewed_object_id=reviewed_object_id,
            user=user,
            ip=client_ip,
            defaults={
                'content_type': content_type,
                'object_id': content_object.pk,
                'reviewed_content_type': reviewed_content_type,
                'reviewed_object_id': reviewed_object_id,
                'user': user,
                'ip': client_ip
            }
        )

        for form in numeric_formset:
            if not form.cleaned_data.get('attribute', None):
                logger.info(f"formset is valid: {numeric_formset.is_valid()} -> Empty Numeric 'attribute' field. Resetting using form's initial data.")
                logger.info(f"{form.cleaned_data}")
                form.cleaned_data['attribute'] = form.initial.get('attribute')

            numeric_rating = form.save(commit=False)
            numeric_rating.review = review
            numeric_rating.save()

            avg_rating, created = AverageRating.objects.get_or_create(
                reviewed_content_type=content_type,
                reviewed_object_id=content_object.pk,
                reviewed_attribute=form.cleaned_data.get('attribute'),
                defaults={
                    'review_count': 1,
                    'review_sum': numeric_rating.review_rating,
                }
            )

            if not created:
                avg_ratings_updates.append({
                    'reviewed_content_type': content_type,
                    'reviewed_object_id': content_object.pk,
                    'reviewed_attribute': form.cleaned_data.get('attribute'),
                    'review_count': 1,
                    'review_sum': numeric_rating.review_rating
                })

        for form in textual_formset:
            if not form.cleaned_data.get('attribute', None):
                logger.info(f"Empty textual 'attribute' field. resetting using form's initial data.")
                logger.info(f"{form.cleaned_data}")
                form.cleaned_data['attribute'] = form.initial.get('attribute')

            textual_feedback = form.save(commit=False)
            textual_feedback.review = review
            textual_feedback.save()

        # todo: this code is unfinished.. it should calculate an overall avg of a dinner... I don't know yet, how
        #  to accomplish it!
        cache_key = f'avg_ratings_{content_type.pk}_{content_object.pk}'
        avg_ratings = cache.get(cache_key)

        if not avg_ratings:
            avg_ratings = list(AverageRating.objects.filter(
                reviewed_content_type=content_type,
                reviewed_object_id=content_object.pk
            ).values('review_sum', 'review_count'))
            cache.set(cache_key, avg_ratings, 300)

        mean_avg_rating = mean([item['review_sum'] / item['review_count'] for item in avg_ratings])


    if avg_ratings_updates:
        for update in avg_ratings_updates:
            AverageRating.objects.filter(
                reviewed_content_type=update['reviewed_content_type'],
                reviewed_object_id=update['reviewed_object_id'],
                reviewed_attribute=update['reviewed_attribute']
            ).update(
                review_count=F('review_count') + update['review_count'],
                review_sum=F('review_sum') + update['review_sum']
            )


def create_review(request):
    content_type_names = request.GET.get('content_types', '').split(',')
    object_ids = request.GET.get('object_ids', '').split(',')
    role = request.GET.get('role', '') # 'guest'
    reviewed_content_type = request.GET.get('reviewed_content_type', None) # 'reservation'
    reviewed_object_id = request.GET.get('reviewed_object_id', None)

    if not reviewed_content_type:
        logger.error("No value provided for 'reviewed_content_type'.")
        raise ValueError("Reviewed content type is required.")

    if request.POST:
        logger.debug(f"context vars_POST: {request.POST}, {content_type_names}, {object_ids}, {role}, {reviewed_content_type}, {reviewed_object_id}")
    elif request.GET:
        logger.debug(f"context vars_GET: {content_type_names}, {object_ids}, {role}, {reviewed_content_type}, {reviewed_object_id}")

    try:
        validate_request_params(content_type_names, object_ids, role)
        reviewed_content_type_instance = get_content_type(reviewed_content_type)
        content_objects = get_content_objects(content_type_names, object_ids)
    except ObjectDoesNotExist:
        logger.error(f"Reviewed Content Type does not exist: {reviewed_content_type}")
        raise ObjectDoesNotExist(f"Reviewed Content Type does not exist: {reviewed_content_type}")
    except Exception as err:
        logger.error(f"Unknown error in 'create_review': {err}")
        raise Exception(f"Unknown error in 'create_review': {err}")

    # Get the ContentType instance -> 'Reservation'
    content_type = ContentType.objects.get(model=reviewed_content_type)

    # Get the model class associated with this ContentType
    model_class = content_type.model_class()
    # Retrieve the specific instance of the model using the object_id
    reservation_instance = model_class.objects.get(id=reviewed_object_id)

    try:
        # initialize formsets
        formsets = get_review_formsets(content_objects, role, request.POST or None)

        if request.method == 'POST':
            all_formset_valid = True

            for numeric_formset, textual_formset, content_object, content_type in formsets:
                if not numeric_formset.is_valid():
                    logger.info(f"Numeric formset not valid: {numeric_formset.errors}, {numeric_formset.non_form_errors()}")
                    all_formset_valid = False
                elif not textual_formset.is_valid():
                    logger.info(f"Textual formsets not valid {textual_formset.errors}, {textual_formset.non_form_errors()}")
                    all_formset_valid = False

            if all_formset_valid:
                client_ip, is_routable = get_client_ip(request)
                save_review(formsets, reviewed_content_type_instance, reviewed_object_id, request.user, client_ip)

                return HttpResponseRedirect(
                    reverse('dining-room-control-center', args=[]),
                    status=302,  # 204 -> no redirect; 302 -> redirect
                    headers={
                        'hx-trigger': json.dumps(
                            {"reviewGuestSubmitted": None,
                             "showMessage": f"Thank you! Your reservation was submitted."}
                        )}
                )

        context = {
            'formsets': formsets,
            'content_types': ','.join(content_type_names),
            'object_ids': ','.join(object_ids),
            'host': reservation_instance.dinner.host,
            'role': role,
            'reviewed_object_id': reviewed_object_id,
            'reviewed_content_type': reviewed_content_type,
        }

    except ValidationError as err:
        logger.error(f"ValidationError in 'create_review': {err}")
        context = {
            'error': str(err),
            'formsets': [],  # todo: why empty list and not formsets varialbe?
            'content_types': ','.join(content_type_names),
            'object_ids': ','.join(object_ids),
            'role': role,
            'reviewed_object_id': reviewed_object_id,
            'reviewed_content_type': reviewed_content_type,
        }

    return render(request, 'rating_system/review_form.html', context)


def review_detail(request):
    pass


def reedit(request, template_name="reviews/review_form.html"):
    """Displays a form to edit a review. This is used if a reviewer re-edits
    a review after she has previewed it.
    """
    # get object
    content_type_id = request.POST.get("content_type_id")
    content_id = request.POST.get("content_id")

    ctype = ContentType.objects.get_for_id(content_type_id)
    obj = ctype.get_object_for_this_type(pk=content_id)

    if reviews_utils.has_rated(request, obj):
        return HttpResponseRedirect(reverse("reviews_already_rated"))

    scores = []
    for i, score in enumerate(SCORE_CHOICES):
        scores.append(
            {
                "title": score[0],
                "value": score[0],
                "current": str(score[0]) == request.POST.get("score"),
                "z_index": 10 - i,
                "width": (i + 1) * 25,
            }
        )

    form = ReviewAddForm(data=request.POST)
    return render(
        request,
        template_name,
        {
            "content_type_id": content_type_id,
            "content_id": content_id,
            "form": form,
            "scores": scores,
            "object": object,
            "show_preview": settings.REVIEWS_SHOW_PREVIEW,
        },
    )


def reedit_or_save(request):
    """Edits or saves a review dependent on which button has been pressed."""
    if request.POST.get("edit"):
        return reedit(request)
    else:
        return save(request)


def save(request):
    """Saves a review."""
    form = ReviewAddForm(data=request.POST)
    form.request = request
    if form.is_valid():
        if not request.session.session_key:
            request.session.create()

        new_review = form.save(commit=False)
        new_review.content_type_id = request.POST.get("content_type_id")
        new_review.content_id = request.POST.get("content_id")
        new_review.session_id = request.session.session_key
        new_review.ip_address = request.META.get("REMOTE_ADDR")
        if request.user.is_authenticated:
            new_review.reviewer = request.user
        new_review.active = not settings.REVIEWS_IS_MODERATED
        new_review.save()

        # Fire up signal
        reviews_signals.review_added.send(new_review)

        # Save data of the rated object within session (for thank-you page)
        request.session["last-rated-object"] = [new_review.content_type_id, new_review.content_id]

        return HttpResponseRedirect(reverse("reviews_thank_you"))


def preview(request, template_name="reviews/review_preview.html"):
    """
    Displays a preview of the review.
    """
    content_type_id = request.POST.get("content_type_id")
    content_id = request.POST.get("content_id")

    ctype = ContentType.objects.get_for_id(content_type_id)
    obj = ctype.get_object_for_this_type(pk=content_id)

    if request.user.is_authenticated():
        name = request.user.full_name
        email = request.user.email
    else:
        name = request.POST.get("user_name")
        email = request.POST.get("user_email")

    return render(
        request,
        template_name,
        {
            "score": float(request.POST.get("score", 0)),
            "object": obj,
            "name": name,
            "email": email,
        },
    )


def success(request, template_name="reviews/thank_you.html"):
    """
    Displays a "thank you" page.
    """
    pass


def already_rated(request, template_name="reviews/already_rated.html"):
    """
    Displays an already rated page.
    """
    return render(request, template_name)