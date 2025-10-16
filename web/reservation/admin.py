from django.contrib import admin

from reservation import models

# Reservation Admin Panel
admin.site.register(models.Reservation,)
admin.site.register(models.SeatReservation,)
