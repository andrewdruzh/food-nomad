from django.contrib import admin
from dinner.models import Dinner, DinnerSchedule, DiningMenu


# Register your models here.
admin.site.register(Dinner,)
admin.site.register(DinnerSchedule,)
admin.site.register(DiningMenu,)
