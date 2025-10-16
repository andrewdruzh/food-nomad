from django.contrib import admin

from dining_table.models import (DiningVenue, DiningTable, Seat)


class DiningTableInline(admin.StackedInline):
    model = DiningVenue
    extra = 0


# DiningTable Admin
admin.site.register(DiningVenue,)
admin.site.register(DiningTable,)
admin.site.register(Seat,)