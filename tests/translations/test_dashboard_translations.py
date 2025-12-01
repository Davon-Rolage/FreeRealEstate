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

def test_dashboard_translations():
    """Test if dashboard translations are working"""
    
    languages = ['en', 'th', 'ru', 'zh_Hans']
    
    print("Testing Dashboard Translations")
    print("=" * 50)
    
    dashboard_strings = [
        "Welcome back,",
        "Agent Dashboard - Manage your properties and client inquiries",
        "User Dashboard - Track your saved properties and searches",
        "Total Listings",
        "Total Views", 
        "Saved Properties",
        "Saved Searches",
        "Messages Sent",
        "Reviews Written",
        "My Recent Listings",
        "Add New",
        "Property",
        "Type",
        "Price",
        "Status",
        "Views",
        "Actions",
        "No listings yet",
        "Start by adding your first property listing.",
        "Recent Messages",
        "View All",
        "Reply",
        "No messages yet",
        "Messages from interested clients will appear here.",
        "Add New Property",
        "View Messages",
        "My Reviews",
        "Performance",
        "Favorite Properties",
        "View Details",
        "Recent Searches",
        "Manage",
        "Run Again",
        "My Favorites",
        "Messages",
        "Recommended for You",
        "View",
        "Browse more properties to get recommendations",
        "ago"
    ]
    
    for lang_code in languages:
        print(f"\nLanguage: {lang_code}")
        print("-" * 30)
        
        # Activate the language
        translation.activate(lang_code)
        
        for string in dashboard_strings:
            translated = _(string)
            if translated != string:
                try:
                    print(f"  {string} -> {translated}")
                except UnicodeEncodeError:
                    print(f"  {string} -> [Translated, Unicode display issue]")
            else:
                print(f"  {string} -> [Not translated]")
    
    print("\n" + "=" * 50)
    print("Dashboard Translation Test Complete")

if __name__ == "__main__":
    test_dashboard_translations()
