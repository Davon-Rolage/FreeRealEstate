from django import forms
from django.utils.translation import gettext_lazy as _
from .models import AgentProfile, Agency


class AgentProfileForm(forms.ModelForm):
    """Form for creating and updating agent profiles"""
    
    class Meta:
        model = AgentProfile
        fields = [
            'agency', 'license_number', 'bio',
            'phone', 'specialties', 'languages'
        ]
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4}),
            'specialties': forms.Textarea(attrs={'rows': 3}),
            'languages': forms.Textarea(attrs={'rows': 2}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['agency'].queryset = Agency.objects.filter(is_active=True)
        self.fields['agency'].empty_label = _("Select an agency")
        
        # Add placeholders
        self.fields['license_number'].widget.attrs['placeholder'] = _("Enter your license number")
        self.fields['bio'].widget.attrs['placeholder'] = _("Tell us about your experience and expertise...")
        self.fields['phone'].widget.attrs['placeholder'] = _("Your contact phone number")
        self.fields['specialties'].widget.attrs['placeholder'] = _("e.g., Residential, Commercial, Luxury Properties")
        self.fields['languages'].widget.attrs['placeholder'] = _("e.g., English, Thai, Chinese")
        
        # Make all fields required except agency
        for field_name, field in self.fields.items():
            if field_name != 'agency':
                field.required = True
