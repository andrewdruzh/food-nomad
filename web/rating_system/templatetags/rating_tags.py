from django import template
from django.contrib.contenttypes.models import ContentType
import logging

from rating_system import utils as reviews_utils
from rating_system.models import Review, AverageRating

register = template.Library()
logger = logging.getLogger(__name__)


@register.inclusion_tag('rating_system/partial/rating.html')
def render_stars(rating):
    """
    Converts a float to a visual representation of a star ratings using the "rating.html" template
    """
    if rating == '':
        rating = 0

    # Determine the number of full stars
    stars_full = int(rating)  # Full stars
    # Check if there is a half star
    has_half = (rating % 1) >= 0.3  # Boolean: True if there is a half star
    # Calculate the number of empty stars
    stars_empty = 5 - stars_full - (1 if has_half else 0)  # Empty stars

    return {
        'stars_full': range(stars_full),  # Create ranges for looping in the template
        'has_half': has_half,  # Include boolean for half star
        'stars_empty': range(stars_empty),  # Create ranges for looping in the template
    }


@register.filter(name='select_review_attributes')
def select_review_attributes(feedbacks, included_attributes):
    """
    Select or filter textual feedback attributes to be displayed

    included_attributes: a comma separated string
    feedbacks:
    """

    included_attributes = included_attributes.split(',')
    logger.debug(f"select_review_attributes -> {included_attributes}")
    logger.debug(f"select_review_attributes -> {[feedback for feedback in feedbacks if feedback.attribute.name in included_attributes]}")
    return [feedback for feedback in feedbacks if feedback.attribute.name in included_attributes]


@register.simple_tag()
def get_overall_average_rating(obj):
    """
    Calculates overall rating across all attributes

    in templates use like this for nice formatting:

    {% get_overall_average_rating instance as overall_avg %}
    {{ overall_avg|floatformat:1|default:"New" }}

    obj: model instance
    """

    return AverageRating.objects.get_overall_average_rating_by_instance(obj) or 0


@register.simple_tag()
def get_total_amount_of_reviews(obj):
    """
    Calculates overall rating across all attributes

    in templates use like this for nice formatting:
    {% get_overall_average_rating instance as overall_avg %}
    {{ overall_avg|floatformat:1|default:"New" }}

    obj: model instance
    """

    return Review.objects.get_total_reviews_by_instance(obj) or 0


@register.inclusion_tag("reviews/reviews_for_instance.html", takes_context=True)
def reviews_for_instance(context, instance):
    # Extract the request from the context
    request = context.get("request")
    # Get the content type for the model instance
    ctype = ContentType.objects.get_for_model(instance)
    # Check if the current user has rated the instance
    has_rated = reviews_utils.has_rated(request, instance)
    # Retrieve the reviews for the instance
    reviews = reviews_utils.get_reviews_for_instance(instance)

    return {
        "reviews": reviews,  # Pass the reviews to the template
        "has_rated": has_rated,  # Pass the rating status to the template
        "content_id": instance.id,  # Pass the content id to the template
        "content_type_id": ctype.id,  # Pass the content type id to the template
        "MEDIA_URL": context.get("MEDIA_URL"),  # Pass the MEDIA_URL from the context to the template
    }
