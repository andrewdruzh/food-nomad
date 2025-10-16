from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


def validate_minimal_dinner_standard(text: str, min: int=80):
    if 80 <= len(text) <= 500:
        raise ValidationError(
            _(f"Your profile text should be between 80 and 500 characters.")
        )
