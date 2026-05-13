from django import forms
from django.db import IntegrityError, transaction
from django.utils.translation import gettext_lazy as _
from .models import AgentProfile, Agency


class AgentProfileForm(forms.ModelForm):
    """Form for creating and updating agent profiles.
    
    Supports typing agency names with autocomplete. If the agency doesn't exist,
    the user must confirm they want to create it.
    
    Use for_verification=True when submitting for verification (strict validation).
    Use for_verification=False when editing profile (relaxed validation).
    """
    
    agency_name = forms.CharField(
        required=False,
        label=_("Agency"),
        widget=forms.TextInput(attrs={
            'list': 'agency-list',
            'placeholder': _('Type or select your agency'),
            'class': 'form-control',
            'id': 'id_agency_name',
            'autocomplete': 'off',
        })
    )
    confirm_new_agency = forms.BooleanField(
        required=False,
        widget=forms.HiddenInput(attrs={'id': 'id_confirm_new_agency'})
    )
    
    class Meta:
        model = AgentProfile
        fields = [
            'license_number', 'bio', 'phone', 'specialties', 'languages'
        ]
        widgets = {
            'license_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('Your real estate license number')
            }),
            'bio': forms.Textarea(attrs={
                'rows': 4,
                'class': 'form-control',
                'placeholder': _('Tell potential clients about yourself, your experience, and what makes you stand out...')
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('Your business contact number')
            }),
            'specialties': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('e.g., Residential, Commercial, Luxury')
            }),
            'languages': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('e.g., English, Thai, Chinese')
            }),
        }
    
    def __init__(self, *args, **kwargs):
        self.for_verification = kwargs.pop('for_verification', False)
        super().__init__(*args, **kwargs)
        
        # Pre-fill agency name when editing an existing profile
        if self.instance.pk and self.instance.agency:
            self.fields['agency_name'].initial = self.instance.agency.name
        
        if self.for_verification:
            # Strict mode: all fields required for verification submission
            self.fields['agency_name'].required = True
            for field_name in ['license_number', 'bio', 'phone', 'specialties', 'languages']:
                self.fields[field_name].required = True
        else:
            # Profile edit mode: all optional
            self.fields['agency_name'].required = False
            for field_name in ['license_number', 'bio', 'phone', 'specialties', 'languages']:
                self.fields[field_name].required = False
    
    def clean(self):
        cleaned_data = super().clean()
        
        if not self.for_verification:
            # Profile edit: skip agency validation
            return cleaned_data
        
        # Verification submission: strict validation
        agency_name = cleaned_data.get('agency_name', '').strip()
        confirm_new = cleaned_data.get('confirm_new_agency')
        
        if not agency_name:
            self.add_error('agency_name', _('Agency is required for verification.'))
        else:
            exists = Agency.objects.filter(name__iexact=agency_name).exists()
            if not exists and not confirm_new:
                self.add_error(
                    'agency_name',
                    _('This agency does not exist yet. Please confirm below if you want to create it.')
                )
        
        return cleaned_data
    
    def save(self, commit=True):
        instance = super().save(commit=False)
        agency_name = self.cleaned_data.get('agency_name', '').strip()
        
        if agency_name:
            # Use transaction + IntegrityError handling to avoid race conditions
            # when two agents create the same agency concurrently
            with transaction.atomic():
                try:
                    agency = Agency.objects.get(name__iexact=agency_name)
                except Agency.DoesNotExist:
                    try:
                        agency = Agency.objects.create(
                            name=agency_name,
                            is_active=True
                        )
                    except IntegrityError:
                        # Another transaction created it; fetch the existing one
                        agency = Agency.objects.get(name__iexact=agency_name)
            instance.agency = agency
        
        if commit:
            instance.save()
        return instance
