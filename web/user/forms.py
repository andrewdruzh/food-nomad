'''
file: user/forms.py

'''
from django import forms
from django.contrib.auth import authenticate, get_user_model, password_validation
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


User = get_user_model()


class CustomUserCreationForm(forms.ModelForm):
    """A form for creating new users. Includes all the required
    fields, plus a repeated password."""

    email = forms.EmailField(max_length=60, label=_('E-Mail'), help_text=_('Enter a valid e-mail address.'))
    first_name = forms.CharField(label=_('First Name'))
    last_name = forms.CharField(label=_('Last Name'))

    password1 = forms.CharField(label=_('Password'),
                                widget=forms.PasswordInput(attrs={'placeholder': '********', 'autocomplete': 'off', 'data-bs-toggle': 'password'}),
                                help_text=password_validation.password_validators_help_text_html())
    password2 = forms.CharField(label=_('Password confirmation'),
                                widget=forms.PasswordInput(attrs={'placeholder': '********', 'autocomplete': 'off', 'data-bs-toggle': 'password'}),
                                )

    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name')

    def clean_password2(self):
        # Check that the two password entries match
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise ValidationError("Passwords don't match")
        return password2

    def save(self, commit=True):
        # Save the provided password in hashed format
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()

        return user


class AccountAuthenticationForm(forms.ModelForm):
    """
    User Form for Login a.k.a authentication
    """
    password = forms.CharField(
        label=_('Password'), widget=forms.PasswordInput(attrs={'placeholder': 'password', 'autocomplete': 'off', 'data-bs-toggle': 'password'})
    )
    email = forms.EmailField(label=_('E-mail'))
    remember_me = forms.BooleanField(
        required=False, initial=False, widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

    class Meta:
        model = User
        fields = ('email', 'password', 'remember_me')

    def clean(self):
        email = self.cleaned_data.get('email')
        password = self.cleaned_data.get('password')

        if not authenticate(email=email, password=password):
            raise ValidationError(_('invalid login credentials!'))


class UserForm(forms.ModelForm):
    """
    User Form for updating user profile
    """

    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name', )
        exclude = ('email', )
        readonly = ('email', )
        widgets = {'password1': forms.PasswordInput(attrs={'placeholder': 'password', 'autocomplete': 'off', 'data-bs-toggle': 'password'}),
                   'password2': forms.PasswordInput(attrs={'placeholder': 'password', 'autocomplete': 'off', 'data-bs-toggle': 'password'})}
