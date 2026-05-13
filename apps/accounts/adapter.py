"""
Custom django-allauth adapters for account merging and preserving project-specific behavior.
"""
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.http import HttpResponseBase
from django.shortcuts import resolve_url

from allauth.account.adapter import DefaultAccountAdapter
from allauth.account.models import EmailAddress
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter

from apps.accounts.models import Profile

User = get_user_model()


class AccountAdapter(DefaultAccountAdapter):
    """
    Custom account adapter that preserves our project-specific signup behavior:
    - Creates Profile on signup
    - All new users are property seekers by default (is_agent=False)
    - Users start inactive until email verification
    - Custom welcome message after login
    """

    def save_user(self, request, user, form, commit=True):
        user = super().save_user(request, user, form, commit=False)

        # All new users are property seekers by default
        user.is_agent = False
        # Require email verification before activation
        user.is_active = False

        if commit:
            user.save()
            # Create profile for the new user
            Profile.objects.get_or_create(user=user)

        return user

    def get_login_redirect_url(self, request):
        next_url = request.GET.get('next')
        if next_url:
            return next_url
        return resolve_url(settings.LOGIN_REDIRECT_URL)

    def get_signup_redirect_url(self, request):
        next_url = request.GET.get('next')
        if next_url:
            return next_url
        return resolve_url(getattr(settings, 'ACCOUNT_SIGNUP_REDIRECT_URL', settings.LOGIN_REDIRECT_URL))

    def get_email_verification_redirect_url(self, email_address):
        """Redirect to dashboard after successful email verification."""
        if self.request.user.is_authenticated:
            return resolve_url('accounts:dashboard')
        return super().get_email_verification_redirect_url(email_address)

    def get_password_change_redirect_url(self, request):
        """Redirect to profile page after successful password change."""
        return resolve_url('accounts:profile')

    def get_email_confirmation_url(self, request, emailconfirmation):
        """Use SITE_URL for confirmation links so mobile/API signups get a valid URL."""
        url = super().get_email_confirmation_url(request, emailconfirmation)
        site_url = getattr(settings, 'SITE_URL', None)
        if site_url and url:
            from urllib.parse import urlsplit, urlunsplit
            parts = urlsplit(url)
            site_parts = urlsplit(site_url)
            url = urlunsplit((
                site_parts.scheme or parts.scheme,
                site_parts.netloc or parts.netloc,
                parts.path,
                parts.query,
                parts.fragment,
            ))
        return url

    def pre_login(self, request, user, *, email_verification, signal_kwargs, email, signup, redirect_url):
        """
        Allow inactive users during signup so that allauth's email verification
        stage can run and send the verification email. Block inactive users
        on normal login attempts.
        """
        if not user.is_active and not signup:
            return self.respond_user_inactive(request, user)
        return None

    def post_login(self, request, user, *, email_verification, signal_kwargs, email, signup, redirect_url):
        """Add custom welcome message after successful login."""
        response = super().post_login(
            request, user,
            email_verification=email_verification,
            signal_kwargs=signal_kwargs,
            email=email,
            signup=signup,
            redirect_url=redirect_url,
        )
        # Override allauth's default logged-in message with our custom welcome
        user_name = user.get_full_name() or user.email
        messages.success(request, f'Welcome back, {user_name}!')
        return response

    def send_account_already_exists_mail(self, email):
        from allauth.account.internal import flows

        signup_url = flows.signup.get_signup_url(self.request)
        password_reset_url = flows.password_reset.get_reset_password_url(
            self.request
        )
        ctx = {
            "email": email,
            "signup_url": signup_url,
            "password_reset_url": password_reset_url,
            "brand_name": getattr(settings, "BRAND_NAME", "FreeRealEstate"),
            "site_url": getattr(settings, "SITE_URL", ""),
        }
        self.send_mail("account/email/account_already_exists", email, ctx)

    def send_confirmation_mail(self, request, emailconfirmation, signup):
        """
        Override to inject brand_name and site_url into the email context,
        so our custom templates can use them instead of raw site domain.
        """
        ctx = {
            "user": emailconfirmation.email_address.user,
            "brand_name": getattr(settings, "BRAND_NAME", "FreeRealEstate"),
            "site_url": getattr(settings, "SITE_URL", ""),
        }
        if getattr(settings, "ACCOUNT_EMAIL_VERIFICATION_BY_CODE_ENABLED", False):
            ctx.update({"code": emailconfirmation.key})
        else:
            ctx.update(
                {
                    "key": emailconfirmation.key,
                    "activate_url": self.get_email_confirmation_url(
                        request, emailconfirmation
                    ),
                }
            )
        if signup:
            email_template = "account/email/email_confirmation_signup"
        else:
            email_template = "account/email/email_confirmation"
        self.send_mail(email_template, emailconfirmation.email_address.email, ctx)

    def pre_authenticate(self, request, **credentials):
        """
        Disable allauth's built-in login rate-limiting.
        Our custom CustomAllauthLoginForm handles brute-force protection
        via cache-based 15-attempt / 24-hour logic.
        """
        pass


class SocialAccountAdapter(DefaultSocialAccountAdapter):
    """
    Custom social account adapter that:
    - Merges social accounts with existing email accounts
    - Creates Profile on social signup
    - Prevents password wipe on email-authenticated merges
    """

    def pre_social_login(self, request, sociallogin):
        """
        If a user with this email already exists, connect the social account
        to that user instead of creating a new one.
        Skips deleted accounts (username starts with 'deleted_').
        Also marks the email as verified and activates the user, since
        the social provider (e.g., Google) has already verified the email.
        """
        if sociallogin.is_existing:
            return

        email = None
        if sociallogin.email_addresses:
            email = sociallogin.email_addresses[0].email
        if not email:
            email = sociallogin.account.extra_data.get('email')

        if email:
            try:
                user = User.objects.get(email__iexact=email)
                # Do not connect to deleted accounts
                if user.username.startswith('deleted_'):
                    return
                # Connect this social login to the existing user.
                # This bypasses allauth's EMAIL_AUTHENTICATION flow and
                # avoids the password-wipe behavior for users who signed
                # up via email/password.
                sociallogin.connect(request, user)

                # The social provider has verified this email, so mark it as
                # verified in allauth and activate the user.
                # This prevents the "please check your email" redirect when
                # ACCOUNT_EMAIL_VERIFICATION is set to 'mandatory'.
                email_addr = EmailAddress.objects.filter(
                    user=user, email__iexact=email
                ).first()
                if email_addr:
                    email_addr.primary = True
                    email_addr.verified = True
                    email_addr.save(update_fields=['primary', 'verified'])
                else:
                    EmailAddress.objects.create(
                        user=user,
                        email=email,
                        primary=True,
                        verified=True,
                    )
                if not user.is_active:
                    user.is_active = True
                if not user.is_verified:
                    user.is_verified = True
                user.save(update_fields=['is_active', 'is_verified'])
            except User.DoesNotExist:
                pass

    def save_user(self, request, sociallogin, form=None):
        """
        Save the user after social signup and ensure a Profile exists.
        Social signups are pre-verified by the provider (e.g., Google),
        so we activate the account immediately — no email verification needed.
        """
        user = super().save_user(request, sociallogin, form)
        # Provider already verified the email; skip our email-verification flow
        if not user.is_active:
            user.is_active = True
        if not user.is_verified:
            user.is_verified = True
        user.save(update_fields=['is_active', 'is_verified'])
        Profile.objects.get_or_create(user=user)
        return user

    def populate_user(self, request, sociallogin, data):
        """
        Populate user fields from social account data.
        Preserves email-based username strategy if username is not set.
        Handles username conflicts by appending a counter.
        """
        user = super().populate_user(request, sociallogin, data)
        email = data.get('email')
        if email and not user.username:
            base_username = email.split('@')[0]
            username = base_username
            counter = 1
            while User.objects.filter(username=username).exists():
                username = f"{base_username}{counter}"
                counter += 1
            user.username = username
        return user
