#!/usr/bin/env python
"""
Unified Translation Management Script for FreeRealEstate Project.

This script consolidates all translation-related functionality:
- Extract new translatable strings from source code
- Fill in missing translations
- Remove fuzzy flags
- Compile .po files to .mo files
- Generate translation statistics

Usage:
    python scripts/manage_translations.py [command]

Commands:
    extract     - Extract new translatable strings (runs makemessages)
    translate   - Fill in missing translations from dictionary
    compile     - Compile .po files to .mo files
    stats       - Show translation statistics
    all         - Run extract, translate, and compile in sequence
    test        - Test translations are working

Examples:
    python scripts/manage_translations.py stats
    python scripts/manage_translations.py translate
    python scripts/manage_translations.py all
"""
import os
import sys
import subprocess
import argparse

# Setup project path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

try:
    import polib
except ImportError:
    print("Error: polib is required. Install with: pip install polib")
    sys.exit(1)

# =============================================================================
# IMPORT TRANSLATIONS FROM DATA FILE
# =============================================================================

# Import translations from the data file
try:
    from apps.core.management.translations_data import (
        TRANSLATIONS_RU,
        TRANSLATIONS_TH,
        TRANSLATIONS_ZH
    )
except ImportError:
    print("Error: Could not import translations from apps.core.management.translations_data")
    print("Using fallback translations (limited)")
    # Fallback translations - minimal set
    TRANSLATIONS_RU = {}
    TRANSLATIONS_TH = {}
    TRANSLATIONS_ZH = {}

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_locale_path(lang_code):
    """Get the path to a language's .po file."""
    return os.path.join(project_root, 'locale', lang_code, 'LC_MESSAGES', 'django.po')


def update_po_file(po_path, translations, remove_fuzzy=True):
    """Update a .po file with translations from the dictionary."""
    if not os.path.exists(po_path):
        print(f"Warning: {po_path} not found")
        return 0, 0
    
    try:
        po = polib.pofile(po_path)
        updated_count = 0
        fuzzy_removed = 0
        
        for entry in po:
            # Skip header entry
            if not entry.msgid:
                continue
                
            # Check if we have a translation for this string
            if entry.msgid in translations:
                new_translation = translations[entry.msgid]
                
                # Update if empty, fuzzy, or different from dictionary
                if not entry.msgstr or 'fuzzy' in entry.flags or entry.msgstr != new_translation:
                    old_translation = entry.msgstr
                    entry.msgstr = new_translation
                    if old_translation != new_translation:
                        updated_count += 1
                    
                # Remove fuzzy flag if present
                if 'fuzzy' in entry.flags and remove_fuzzy:
                    entry.flags.remove('fuzzy')
                    fuzzy_removed += 1
        
        # Also remove fuzzy flags from entries that already have translations
        if remove_fuzzy:
            for entry in po.fuzzy_entries():
                if entry.msgstr and entry.msgstr.strip():
                    entry.flags.remove('fuzzy')
                    fuzzy_removed += 1
        
        po.save()
        return updated_count, fuzzy_removed
        
    except Exception as e:
        print(f"Error updating {po_path}: {e}")
        return 0, 0


def compile_po_file(po_path):
    """Compile a .po file to .mo file."""
    if not os.path.exists(po_path):
        print(f"Warning: {po_path} not found")
        return False
    
    try:
        po = polib.pofile(po_path)
        mo_path = po_path.replace('.po', '.mo')
        po.save_as_mofile(mo_path)
        return True
    except Exception as e:
        print(f"Error compiling {po_path}: {e}")
        return False


def get_stats(po_path):
    """Get translation statistics for a .po file."""
    if not os.path.exists(po_path):
        return None
    
    try:
        po = polib.pofile(po_path)
        total = len(po)
        translated = len(po.translated_entries())
        untranslated = len(po.untranslated_entries())
        fuzzy = len(po.fuzzy_entries())
        
        # Calculate percentage (excluding fuzzy from translated)
        if total > 0:
            percentage = ((translated - fuzzy) / total) * 100
        else:
            percentage = 0
        
        return {
            'total': total,
            'translated': translated,
            'untranslated': untranslated,
            'fuzzy': fuzzy,
            'percentage': percentage
        }
    except Exception as e:
        print(f"Error reading {po_path}: {e}")
        return None


# =============================================================================
# COMMAND FUNCTIONS
# =============================================================================

def cmd_extract():
    """Extract translatable strings from source code."""
    print("=" * 60)
    print("Extracting Translatable Strings")
    print("=" * 60)
    
    # Run Django's makemessages command
    os.chdir(project_root)
    
    languages = ['ru', 'th', 'zh']
    
    for lang in languages:
        print(f"\nExtracting for {lang}...")
        result = subprocess.run(
            ['python', 'manage.py', 'makemessages', '-l', lang, '--ignore=venv/*', '--ignore=node_modules/*'],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print(f"  Success: {lang}")
        else:
            print(f"  Error: {result.stderr}")
    
    print("\nExtraction complete!")


def cmd_translate():
    """Fill in missing translations from dictionaries."""
    print("=" * 60)
    print("Filling Missing Translations")
    print("=" * 60)
    
    languages = {
        'ru': TRANSLATIONS_RU,
        'th': TRANSLATIONS_TH,
        'zh': TRANSLATIONS_ZH,
    }
    
    total_updated = 0
    total_fuzzy_removed = 0
    
    for lang_code, translations in languages.items():
        po_path = get_locale_path(lang_code)
        print(f"\nProcessing {lang_code}...")
        
        updated, fuzzy_removed = update_po_file(po_path, translations)
        total_updated += updated
        total_fuzzy_removed += fuzzy_removed
        
        print(f"  Updated: {updated} entries")
        print(f"  Fuzzy flags removed: {fuzzy_removed}")
    
    print("\n" + "=" * 60)
    print(f"Total entries updated: {total_updated}")
    print(f"Total fuzzy flags removed: {total_fuzzy_removed}")
    print("=" * 60)


def cmd_compile():
    """Compile .po files to .mo files."""
    print("=" * 60)
    print("Compiling Translation Files")
    print("=" * 60)
    
    languages = ['ru', 'th', 'zh']
    
    for lang_code in languages:
        po_path = get_locale_path(lang_code)
        print(f"\nCompiling {lang_code}...")
        
        if compile_po_file(po_path):
            print(f"  Success: {po_path.replace('.po', '.mo')}")
        else:
            print(f"  Failed!")
    
    print("\nCompilation complete!")
    print("Restart your Django server to see the changes.")


def cmd_stats():
    """Show translation statistics."""
    print("=" * 60)
    print("Translation Statistics")
    print("=" * 60)
    
    languages = ['ru', 'th', 'zh']
    
    for lang_code in languages:
        po_path = get_locale_path(lang_code)
        stats = get_stats(po_path)
        
        if stats:
            print(f"\n{lang_code.upper()}:")
            print(f"  Total entries:    {stats['total']}")
            print(f"  Translated:       {stats['translated']}")
            print(f"  Untranslated:     {stats['untranslated']}")
            print(f"  Fuzzy:            {stats['fuzzy']}")
            print(f"  Completion:       {stats['percentage']:.1f}%")
            
            # Show status indicator
            if stats['percentage'] >= 100 and stats['fuzzy'] == 0:
                print(f"  Status:           [OK] COMPLETE")
            elif stats['percentage'] >= 80:
                print(f"  Status:           [--] MOSTLY COMPLETE")
            else:
                print(f"  Status:           [  ] INCOMPLETE")
        else:
            print(f"\n{lang_code.upper()}: Not found")
    
    print("\n" + "=" * 60)


def cmd_all():
    """Run extract, translate, and compile in sequence."""
    cmd_extract()
    print("\n")
    cmd_translate()
    print("\n")
    cmd_compile()
    print("\n")
    cmd_stats()


def cmd_test():
    """Test that translations are working."""
    print("=" * 60)
    print("Testing Translations")
    print("=" * 60)
    
    # Setup Django
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'FreeRealEstate.settings')
    
    try:
        import django
        django.setup()
        
        from django.utils.translation import activate, gettext as _
        
        test_strings = [
            "Home",
            "Properties",
            "Search",
            "Contact us",
            "Login",
            "Register",
            "Profile",
            "Messages",
            "Favorites",
            "Privacy Policy",
            "Terms of Service",
        ]
        
        languages = ['en', 'th', 'ru', 'zh']
        
        for lang in languages:
            activate(lang)
            print(f"\n{lang.upper()}:")
            print("-" * 40)
            for string in test_strings:
                translated = _(string)
                status = "[OK]" if translated != string or lang == 'en' else "[  ]"
                print(f"  {status} {string:20} -> {translated}")
        
        print("\n" + "=" * 60)
        print("Test Complete!")
        
    except Exception as e:
        print(f"Error: {e}")
        print("Make sure Django is properly configured.")


# =============================================================================
# MAIN
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description='Unified Translation Management Script for FreeRealEstate',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Commands:
  extract     Extract new translatable strings (runs makemessages)
  translate   Fill in missing translations from dictionary
  compile     Compile .po files to .mo files
  stats       Show translation statistics
  all         Run extract, translate, and compile in sequence
  test        Test translations are working

Examples:
  python scripts/manage_translations.py stats
  python scripts/manage_translations.py translate
  python scripts/manage_translations.py all
        """
    )
    
    parser.add_argument(
        'command',
        nargs='?',
        default='stats',
        choices=['extract', 'translate', 'compile', 'stats', 'all', 'test'],
        help='Command to run (default: stats)'
    )
    
    args = parser.parse_args()
    
    commands = {
        'extract': cmd_extract,
        'translate': cmd_translate,
        'compile': cmd_compile,
        'stats': cmd_stats,
        'all': cmd_all,
        'test': cmd_test,
    }
    
    commands[args.command]()


if __name__ == '__main__':
    main()
