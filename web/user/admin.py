from django.contrib import admin
from django.contrib.auth.admin import UserAdmin  # Helper Class for creating user admin pages

from .forms import CustomUserCreationForm  #, CustomUserChangeForm
from user_profile.models import UserAddress, UserProfile

from django.contrib.auth import get_user_model
User = get_user_model()


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    extra = 0


class UserAddressesInline(admin.StackedInline):
    model = UserAddress
    extra = 0


class CustomUserAdmin(UserAdmin):
    # fields to be used in editing users
    fieldsets = (
        (None, {'fields': ('email', 'first_name', 'last_name')})
    )

    # fields to be used for creating new user
    add_fieldsets = (
        (None, {'fields': ('email', 'first_name', 'last_name', 'password1', 'password2')}),
    )

    model = User
    ordering = ['email']
    inlines = [UserProfileInline, UserAddressesInline]

    list_display = ('email', 'date_joined', 'last_login', 'admin', 'staff')
    search_fields = ('email',)
    readonly_fields = ('date_joined', 'last_login',)

    filter_horizontal = ()
    list_filter = ()
    fieldsets = ()


admin.site.register(User, CustomUserAdmin)
