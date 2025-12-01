#!/usr/bin/env python
import os
import sys
import django

# Set console encoding to UTF-8
if sys.platform == 'win32':
    import locale
    import codecs
    # Try to set console to UTF-8
    try:
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.detach())
        sys.stderr = codecs.getwriter('utf-8')(sys.stderr.detach())
    except:
        pass

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'FreeRealEstate.settings')

# Configure Django
django.setup()

from django.utils import translation
from django.utils.translation import gettext as _

def test_form_translations():
    """Test if form field translations are working"""
    
    languages = ['en', 'th', 'ru', 'zh_Hans']
    
    print("Testing Form Field Translations")
    print("=" * 50)
    
    form_strings = [
        "Welcome Back",
        "Sign in to your account",
        "Email Address",
        "Password",
        "Enter your password",
        "Remember me",
        "Forgot password?",
        "Sign In",
        "Don't have an account?",
        "Create an account",
        "Create Account",
        "Join our real estate community",
        "Account Type",
        "Property Seeker",
        "Real Estate Agent",
        "Personal Information",
        "First Name",
        "Last Name",
        "Account Details",
        "Confirm Password",
        "Minimum 8 characters",
        "We'll send a confirmation email to this address",
        "Continue with Google",
        "Security Notice:",
        "Your login is encrypted and secure."
    ]
    
    for lang_code in languages:
        print(f"\nLanguage: {lang_code}")
        print("-" * 30)
        
        # Activate the language
        translation.activate(lang_code)
        
        for string in form_strings:
            translated = _(string)
            if translated != string:
                try:
                    print(f"  {string} -> {translated}")
                except UnicodeEncodeError:
                    print(f"  {string} -> [Translated, Unicode display issue]")
            else:
                print(f"  {string} -> [Not translated]")
    
    print("\n" + "=" * 50)
    print("Form Translation Test Complete")

if __name__ == "__main__":
    test_form_translations()
