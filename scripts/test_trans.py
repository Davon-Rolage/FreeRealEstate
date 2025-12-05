#!/usr/bin/env python
"""Test translation functionality."""
import os
import sys
import io

# Fix Windows console encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'FreeRealEstate.settings')

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

import django
django.setup()

from django.utils.translation import activate, gettext as _

def test_translations():
    """Test translations for all supported languages."""
    test_strings = [
        "Home",
        "Properties",
        "Search",
        "Agents",
        "Login",
        "Register",
        "First",
        "Previous",
        "Next",
        "Last",
        "Dashboard",
        "Profile",
        "Messages",
        "Favorites",
    ]
    
    languages = ['en', 'th', 'ru', 'zh_Hans']
    
    print("=" * 70)
    print("Translation Test Results")
    print("=" * 70)
    
    for lang in languages:
        activate(lang)
        print(f"\n{lang.upper()}:")
        print("-" * 40)
        for string in test_strings:
            translated = _(string)
            status = "OK" if translated != string or lang == 'en' else "MISSING"
            print(f"  {string:20} -> {translated:20} [{status}]")
    
    print("\n" + "=" * 70)
    print("Test Complete!")
    print("=" * 70)

if __name__ == "__main__":
    test_translations()
