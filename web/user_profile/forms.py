"""
File: user_profile/forms.py
"""
from django import forms
from django.utils.translation import gettext_lazy as _
from datetime import datetime

from user_profile.models.user_profile import UserProfile
from user_profile.models.user_addresses import UserAddress
from main.src.mixins.image_editing import ImageEditing


class DateInput(forms.DateInput):
    input_type = 'date'


class UserProfileForm(forms.ModelForm):

    class Meta:
        model = UserProfile
        fields = '__all__'
        exclude = ('email', 'host', 'pic_orig', 'pic_1x1')
        read_only = ('user_updated_at',)

        YEARS = [year for year in range(datetime.now().year - 13, datetime.now().year - 120, -1)]

        widgets = {
            'birthdate': DateInput(),
        }


class ProfilePictureForm(forms.ModelForm, ImageEditing):
    """
    Form for image cropping
    """
    x = forms.FloatField(widget=forms.HiddenInput())
    y = forms.FloatField(widget=forms.HiddenInput())
    width = forms.FloatField(widget=forms.HiddenInput())
    height = forms.FloatField(widget=forms.HiddenInput())

    class Meta:
        model = UserProfile
        fields = ('pic_orig', 'pic_1x1', 'x', 'y', 'width', 'height', )
        exclude = ('pic_1x1',)

    def save(self, commit=True):
        instance = super(ProfilePictureForm, self).save(commit=False)

        if self.has_changed() and all(
                str(value) not in ['', None, 'None'] for value in [
                    self.cleaned_data.get('x'),
                    self.cleaned_data.get('y'),
                    self.cleaned_data.get('width'),
                    self.cleaned_data.get('height')
                ]
        ):
            dimension = (900, 900)
            image_field_orig = 'pic_orig'
            image_field_resized = 'pic_1x1'

            return self.save_form(self,
                                  commit=commit,
                                  image_field_orig=image_field_orig,
                                  image_field_resized=image_field_resized,
                                  resize_dimension=dimension)

        if commit:
            instance.save()

        return instance


class UserAddressForm(forms.ModelForm):

    ADDRESS_TYPE_CHOICES = [
        ('d', _('dining table')),
        ('i', _('invoice address')),
    ]

    address_type = forms.ChoiceField(choices=ADDRESS_TYPE_CHOICES)

    class Meta:
        model = UserAddress
        fields = '__all__'
        exclude = ('email', 'address_type',)  # IMPORTANT: exclude foreign key, so form validates

    def clean(self):
        cleaned_data = super().clean()

        # Validate address fields
        fields_to_validate = ['address_1', 'address_1_house_nr', 'zip_code', 'city', 'country']

        # Check which fields have values (are not empty or None)
        filled_fields = [field for field in fields_to_validate if cleaned_data.get(field) not in ['', None]]

        if filled_fields and len(filled_fields) != len(fields_to_validate):
            error_message = _("Provide complete address information.")

            for field in fields_to_validate:
                if field not in filled_fields:  # Add an error only to the empty fields
                    self.add_error(field, error_message)

        return cleaned_data
