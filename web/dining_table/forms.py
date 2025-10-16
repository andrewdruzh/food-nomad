"""
file: /dining_table/forms.py
"""

from django import forms
from django.forms import modelformset_factory
from dining_table.models import DiningVenue, DiningTable, Status
from user_profile.models import UserAddress


class DiningVenueForm(forms.ModelForm):
    """
    Form to create 1:1 relationship between UserAddress & DiningVenue
    todo: consider creating relationship upon registration of address
    """
    class Meta:
        model = DiningVenue
        fields = '__all__'
        exclude = ('', )

    def __init__(self, user=None, *args, **kwargs):
        """
        method to limit dropdown to user relevant data
        source: https://stackoverflow.com/questions/43834086/django-foreign-key-dropdown-filter
        """

        super(DiningVenueForm, self).__init__(*args, **kwargs)

        # Apply the queryset filter for the dining_venue field
        self.fields['dining_venue'].queryset = UserAddress.objects.filter_dining_table_addresses(user_id=user)

        # Store the initial value of dining_venue field
        initial_dining_venue = self.initial.get('dining_venue', None)

        # Set the initial value of dining_venue field after filtering
        if initial_dining_venue:
            self.initial['dining_venue'] = initial_dining_venue


class DiningTableForm(forms.ModelForm):

    class Meta:
        model = DiningTable
        fields = '__all__'

    def __init__(self, user=None, *args, **kwargs):
        """
        method to limit dropdown to user relevant data
        source: https://stackoverflow.com/questions/43834086/django-foreign-key-dropdown-filter
        """
        super(DiningTableForm, self).__init__(*args, **kwargs)
        self.fields['dining_venue'].queryset = DiningVenue.objects.filter_dining_venues_by_user(user_id=user)


class DiningTableFormset(forms.ModelForm):

    class Meta:
        model = DiningTable
        fields = '__all__'
        exclude = ('dining_venue',)  # foreign key is auto-populated in views.py

    class Media(object):
        from djangoformsetjs.utils import formset_media_js

        js = formset_media_js + (
            # Other form media here
        )


DiningTableFormset = modelformset_factory(DiningTable,
                                          form=DiningTableFormset,
                                          extra=0,
                                          can_delete=True,
                                          )
