from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from datetime import date


def validate_unique_home_address(value1, value2):
    print(f"Test Validator: value: {value1}, {value2}")


def validate_user_information(text: str):
    if 80 <= len(text) <= 500:
        raise ValidationError(
            _(f"Your profile text should be between 80 and 500 characters.")
        )


def validate_minimum_age(birthdate: date):
    today = date.today()

    minimum_age = today.replace(year=today.year - 13)

    # Check if the provided date is later than 13 years ago
    if birthdate >= minimum_age:
        raise ValidationError(
            _(f'You must be older than {minimum_age}.')
        )
