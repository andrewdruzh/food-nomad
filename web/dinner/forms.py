"""
file: /dinner/forms.py
"""

from django import forms
from django.forms import modelformset_factory
from dinner.models import Dinner, DinnerSchedule, DiningMenu
from dining_table.models import DiningVenue
from django.utils.translation import gettext_lazy as _


class DinnerForm(forms.ModelForm):

    class Meta:
        model = Dinner
        fields = '__all__'
        exclude = ('dining_menu', 'host', 'dining_venue', 'language')
        widgets = {'dinner_description': forms.Textarea}

    def __init__(self, user, *args, **kwargs):
        """
        method to limit dropdown to user relevant data
        source: https://stackoverflow.com/questions/43834086/django-foreign-key-dropdown-filter
        """
        super(DinnerForm, self).__init__(*args, **kwargs)


class DinnerOnlineSwitch(forms.ModelForm):

    class Meta:
        model = Dinner
        fields = ('status',)


class SelectDiningVenueForm(forms.ModelForm):
    """
    Form to select venue of event.
    """
    seats = forms.IntegerField(min_value=1, max_value=15, step_size=1, label=_('guests'))

    class Meta:
        model = Dinner
        fields = ('dining_venue',)

    def __init__(self, user, *args, **kwargs):
        """
        method to limit dropdown to user relevant data
        source: https://stackoverflow.com/questions/43834086/django-foreign-key-dropdown-filter
        """
        super(SelectDiningVenueForm, self).__init__(*args, **kwargs)

        try:
            # Update the queryset of the 'dining_venue' field
            self.fields['dining_venue'].queryset = DiningVenue.objects.filter_dining_venues_by_user(user_id=user)
            self.fields['dining_venue'].label_from_instance = lambda obj: f"{obj.dining_venue.full_address}"

            # Set a default value (e.g., the ID of the default dining venue)
            self.fields['dining_venue'].initial = DiningVenue.objects.get_home_address_by_user(user_id=user)  # Replace with the actual default ID

        except KeyError as err:
            print(f'SelectDiningVenueForm --> {type(self)}: No data entry for key {err}')
            raise KeyError()


class DiningMenuForm(forms.ModelForm):

    class Meta:
        model = DiningMenu
        fields = ('menu', 'price',)


DiningMenuFormset = modelformset_factory(
    model=DiningMenu,
    form=DiningMenuForm,
    extra=0,
    can_delete=True,
    max_num=15,
)

class DinnerScheduleForm(forms.ModelForm):
    weekday = forms.MultipleChoiceField(choices=DinnerSchedule.DAYS_OF_WEEK,
                                        required=False,
                                        widget=forms.CheckboxInput)

    from_hour = forms.DateField()
    to_hour = forms.DateField()

    class Meta:
        model = DinnerSchedule
        fields = '__all__'
        exclude = ('dinner',)
        widgets = {'from_hour': forms.DateInput(attrs={'class': 'timepicker'}),
                   'to_hour': forms.DateInput(attrs={'class': 'timepicker'}),
                   }
