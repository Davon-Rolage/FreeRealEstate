from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.tokens import default_token_generator as django_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.utils.translation import gettext_lazy as _

from allauth.account.forms import LoginForm, SignupForm, ResetPasswordForm
from allauth.account import app_settings as allauth_account_settings
from allauth.account.adapter import get_adapter
from allauth.account.app_settings import LoginMethod
from allauth.account.internal import flows
from allauth.account.utils import filter_users_by_email, user_pk_to_url_str
from allauth.core.internal.httpkit import get_client_ip

from .models import User, Profile
from .utils import record_failed_login, is_login_blocked, clear_failed_login_attempts, get_remaining_attempts


class CustomAllauthLoginForm(LoginForm):
    """
    Custom allauth login form that preserves project-specific behaviors:
    - Email or username login
    - Custom cache-based brute-force protection (15 attempts / 24h)
    - Bootstrap widget styling
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Style the login field to match our Bootstrap templates
        self.fields["login"].widget.attrs.update({
            "class": "form-control form-control-lg",
            "placeholder": _("your@email.com or username"),
            "autofocus": True,
        })
        self.fields["password"].widget.attrs.update({
            "class": "form-control form-control-lg",
            "placeholder": _("Enter your password"),
        })
        if "remember" in self.fields:
            self.fields["remember"].widget.attrs.update({
                "class": "form-check-input",
            })

    def _clean_with_password(self, credentials: dict):
        """
        Override to inject custom rate limiting around allauth authentication.
        We disable allauth's built-in pre_authenticate rate limiting in the
        adapter and use our own 15-attempt / 24-hour cache-based logic.
        """
        login_value = self.cleaned_data.get("login", "").strip()
        ip_address = get_client_ip(self.request) or ""

        # Check custom block
        if is_login_blocked(login_value, ip_address):
            raise get_adapter().validation_error("too_many_login_attempts")

        try:
            result = super()._clean_with_password(credentials)
        except forms.ValidationError:
            # Record failed attempt
            if login_value:
                username_attempts, ip_attempts = record_failed_login(login_value, ip_address)
                remaining = get_remaining_attempts(login_value, ip_address)
                if remaining > 0:
                    raise forms.ValidationError(
                        _('Invalid login credentials. %(remaining)d attempt%(plural)s remaining.')
                        % {"remaining": remaining, "plural": "" if remaining == 1 else "s"}
                    )
                else:
                    raise forms.ValidationError(
                        _(
                            "Too many failed login attempts. Your account has been temporarily "
                            "blocked for 24 hours. Please reset your password or try again later."
                        )
                    )
            raise

        # Success — clear failed attempts
        if login_value:
            clear_failed_login_attempts(login_value, ip_address)
        return result


class CustomAllauthSignupForm(SignupForm):
    """
    Custom allauth signup form that auto-sets username from email
    (preserves current behavior where username == email).
    """

    def __init__(self, *args, **kwargs):
        # If bound form with email but no username, inject username=email
        # into the data so allauth's validation runs correctly.
        data = kwargs.get("data")
        if data is not None:
            data = data.copy()
            email = data.get("email", "")
            if email and not data.get("username"):
                data["username"] = email
            kwargs["data"] = data
        elif args and args[0] is not None:
            data = args[0].copy()
            email = data.get("email", "")
            if email and not data.get("username"):
                data["username"] = email
            args = (data,) + args[1:]

        super().__init__(*args, **kwargs)

        # Hide username field — users sign up with email only
        if "username" in self.fields:
            self.fields["username"].widget = forms.HiddenInput()
            self.fields["username"].required = False

        # Style fields to match Bootstrap templates
        if "email" in self.fields:
            self.fields["email"].widget.attrs.update({
                "class": "form-control form-control-lg",
                "placeholder": _("your@email.com"),
                "autofocus": True,
            })
        if "password1" in self.fields:
            self.fields["password1"].widget.attrs.update({
                "class": "form-control form-control-lg",
                "placeholder": _("Create a password"),
            })
        if "password2" in self.fields:
            self.fields["password2"].widget.attrs.update({
                "class": "form-control form-control-lg",
                "placeholder": _("Confirm your password"),
            })


class CustomAllauthResetPasswordForm(ResetPasswordForm):
    """
    Custom allauth password-reset form that preserves the DEBUG-mode bypass
    and finds users regardless of is_active status.
    """

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        email = get_adapter().clean_email(email)
        # Override: find users regardless of is_active to match current behavior
        self.users = filter_users_by_email(email)
        if not self.users and not allauth_account_settings.PREVENT_ENUMERATION:
            raise get_adapter().validation_error("unknown_email")
        return self.cleaned_data["email"]

    def save(self, request, **kwargs):
        if settings.DEBUG:
            email = self.cleaned_data["email"]
            if self.users:
                user = self.users[0]
                token_generator = kwargs.get(
                    "token_generator",
                    allauth_account_settings.PASSWORD_RESET_TOKEN_GENERATOR(),
                )
                temp_key = token_generator.make_token(user)
                uid = user_pk_to_url_str(user)
                key = f"{uid}-{temp_key}"
                reset_url = get_adapter(request).get_reset_password_from_key_url(key)
                request.session["debug_reset_url"] = reset_url
                messages.info(
                    request,
                    f"DEBUG MODE: Reset link generated. Click here or copy this URL: {reset_url}",
                )
            else:
                messages.error(request, "No account found with that email address.")
            return email
        return super().save(request, **kwargs)


class UserUpdateForm(forms.ModelForm):
    """Form for updating user information"""
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'phone_number', 'date_of_birth')
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }


class UserProfileUpdateForm(forms.ModelForm):
    """Form for updating user profile"""
    class Meta:
        model = Profile
        fields = ('bio', 'phone', 'location', 'website')
        widgets = {
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'website': forms.URLInput(attrs={'class': 'form-control'}),
        }
