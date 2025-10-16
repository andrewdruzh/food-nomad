from django import forms
from django.forms import modelformset_factory, BaseModelFormSet
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from rating_system.models import Review, ReviewAttribute, NumericRating, TextualFeedback

import logging

logger = logging.getLogger(__name__)


class ReviewForm(forms.ModelForm):
    """
    Form to add a review. Assumes that users must be authenticated.
    """
    class Meta:
        model = Review
        fields = ("content_type", "object_id",  "user", "ip")
        exclude = ("user",)

    def __init__(self, *args, **kwargs):
        # Extract the request object if passed and remove it from kwargs
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)

    def clean(self):
        """
        Ensure the form is being submitted by an authenticated user.
        """
        cleaned_data = super().clean()

        if self.request is None:
            raise ValidationError(_("Request is not available in form processing."))

        if self.request.user.is_anonymous:
            raise ValidationError(_("You must be logged in to submit a review."))

        return self.cleaned_data

    def save(self, commit=True):
        """
        Save the form instance and set the user to the current user on save.
        """
        instance = super().save(commit=False)
        # Set the current user from the request
        instance.user = self.request.user

        if commit:
            instance.save()

        return instance


class NumericRatingForm(forms.ModelForm):
    class Meta:
        model = NumericRating
        fields = ('review', 'attribute', 'review_rating')
        exclude = ('review',)
        widgets = {'attribute': forms.HiddenInput()}


class BaseNumericRatingFormSet(BaseModelFormSet):
    # todo: why do I have to put a custom field validation in place? Normally, this should already be taken care
    #  of the model option blank=false.

    def clean(self):
        if any(self.errors):
            return None

        for form in self.forms:
            if self.can_delete and self._should_delete_form(form):
                continue

            review_rating = form.cleaned_data.get('review_rating')

            if review_rating in [None, '']:
                form.add_error('review_rating', ValidationError(_("This field is required.")))
                logger.debug(f"Form field not validating: {form.errors}")


class TextualFeedbackForm(forms.ModelForm):
    class Meta:
        model = TextualFeedback
        fields = ('review', 'attribute', 'review_text')
        exclude = ('review',)
        widgets = {'attribute': forms.HiddenInput()}


def get_review_formsets(content_objects, role, data=None):
    """
    Initializes and returns formsets for reviewing content objects based on their attributes.

    Parameters:
    content_objects (list of tuples): A list of tuples, where each tuple contains a content type
                                      and a content object to be reviewed.
    role (str): The role of the user, either 'host' or 'guest'. Determines which attributes are
                excluded based on the role.

    Returns:
    tuple: A tuple containing:
        - formsets (list): A list of tuples, where each tuple contains a numeric formset,
                           a textual formset, the content object (id), and its content type.
        - numeric_formset_classes (dict): A dictionary mapping content object primary keys to their
                                          corresponding NumericRating formset classes.
        - textual_formset_classes (dict): A dictionary mapping content object primary keys to their
                                          corresponding TextualFeedback formset classes.
    """
    role = role.lower()  # Convert role to lowercase for consistency
    assert role in ['host', 'guest'], f"{role} is not a valid role. Provide 'host' or 'guest'"

    formsets = []
    method = "GET"

    if data:
        method = "POST"

    # Loop through each content type and content object
    for content_type, content_object in content_objects:
        # Get attributes associated with the content type
        attributes = ReviewAttribute.objects.filter(content_type=content_type)

        if role == 'host':
            # Exclude attributes based on the role
            attributes = attributes.exclude(content_type__model='user', is_host=True)
        elif role == 'guest':
            attributes = attributes.exclude(content_type__model='user', is_host=False)

        # Separate attributes into numeric and textual
        numeric_attributes = attributes.filter(is_textual=False)
        textual_attributes = attributes.filter(is_textual=True)

        # Create formsets for numeric and textual ratings
        NumericRatingFormSet = modelformset_factory(
            NumericRating,
            form=NumericRatingForm,
            formset=BaseNumericRatingFormSet,
            extra=len(numeric_attributes),
            can_delete=False
        )

        TextualFeedbackFormSet = modelformset_factory(
            TextualFeedback,
            form=TextualFeedbackForm,
            extra=len(textual_attributes),
            can_delete=False
        )

        # Initialize formsets with initial data
        numeric_initial_data = [{'attribute': attr} for attr in numeric_attributes]
        textual_initial_data = [{'attribute': attr} for attr in textual_attributes]

        # Merge initial data with POST data if POST data is provided
        if data:
            numeric_formset_data = data.copy()
            textual_formset_data = data.copy()
            for i, initial in enumerate(numeric_initial_data):
                for key, value in initial.items():
                    numeric_formset_data[f'numeric_{content_object.pk}-{i}-{key}'] = value
            for i, initial in enumerate(textual_initial_data):
                for key, value in initial.items():
                    textual_formset_data[f'textual_{content_object.pk}-{i}-{key}'] = value
        else:
            numeric_formset_data = None
            textual_formset_data = None

        numeric_formset = NumericRatingFormSet(
            data=numeric_formset_data,
            queryset=NumericRating.objects.none(),
            initial=numeric_initial_data,
            prefix=f'numeric_{content_object.pk}'
        )

        textual_formset = TextualFeedbackFormSet(
            data=textual_formset_data,
            queryset=TextualFeedback.objects.none(),
            initial=textual_initial_data,
            prefix=f'textual_{content_object.pk}'
        )

        if data:
            logger.debug(f"get_review_formsets -> Numeric FormSet is valid: {numeric_formset.is_valid()}")
            logger.debug(f"get_review_formsets -> Textual FormSet is valid: {textual_formset.is_valid()}")

        formsets.append((numeric_formset, textual_formset, content_object, content_type))

    logger.debug(f"Method: {method} - passed attributes -> {attributes}")

    return formsets

