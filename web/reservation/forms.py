"""
module: reservation
file: forms.py
"""

from django import forms
from dynamic_forms import DynamicField, DynamicFormMixin

# Import Models
from reservation.models import Reservation


class ReservationForm(DynamicFormMixin, forms.ModelForm):

    def filter_available_seats(form):
        try:
            # query on date selection
            selected_date = form.context['selected_date']
            dinner = form.context['dinner']
            guests = form.context['amount_guests']
            seats_available = Reservation.objects.filter_seats_available_by_dinner_date(dinner=dinner, date=selected_date)
        except TypeError:
            # initial query on page load
            default_date = form['date'].value()
            dinner = form['dinner'].value()
            guests = form['amount_guests'].value()
            seats_available = Reservation.objects.filter_seats_available_by_dinner_date(dinner=dinner, date=default_date)

        return seats_available

    payment_method = forms.ChoiceField(choices=Reservation.PaymentMethods.choices, required=False)  # todo: remove required false

    seat_reservation = DynamicField(
        forms.ModelMultipleChoiceField,
        queryset=filter_available_seats,
        initial=filter_available_seats,
        required=False,
    )

    class Meta:
        model = Reservation
        widgets = {'message_guest': forms.Textarea}
        fields = ('amount_guests', 'date', 'dinner', 'guest', "message_guest")
        exclude = ('guest', 'seat_reservation')


class ConfirmReservationForm(forms.ModelForm):

    class Meta:
        model = Reservation
        fields = ('confirmation_status', )
        exclude = ('dinner', )
