from django.contrib import admin
from user_profile.models.user_addresses import UserAddress, GeoLocation
from user_profile.models.user_profile import UserProfile

admin.site.register(UserAddress)
admin.site.register(GeoLocation)
admin.site.register(UserProfile)

# Register your models here.
