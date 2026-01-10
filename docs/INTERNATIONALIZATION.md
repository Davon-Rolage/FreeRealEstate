# Internationalization (i18n) Guide

This guide explains how to handle internationalization in the FreeRealEstate project, including how to add new languages, translate content, and manage translation files.

## Overview

The project uses Django's built-in internationalization framework to support multiple languages:

- **English (en)** - Default language
- **Thai (th)** - ไทย
- **Russian (ru)** - Русский
- **Chinese Simplified (zh)** - 中文

## Project Structure

```
FreeRealEstate/
├── locale/
│   ├── en/
│   │   └── LC_MESSAGES/
│   │       └── django.po
│   ├── ru/
│   │   └── LC_MESSAGES/
│   │       ├── django.po
│   │       └── django.mo
│   ├── th/
│   │   └── LC_MESSAGES/
│   │       ├── django.po
│   │       └── django.mo
│   └── zh/
│       └── LC_MESSAGES/
│           ├── django.po
│           └── django.mo
├── scripts/
│   └── manage_translations.py  # Unified translation management script
└── FreeRealEstate/
    └── settings.py             # Language configuration
```

## Configuration

### Django Settings (`FreeRealEstate/settings.py`)

```python
# Internationalization
LANGUAGE_CODE = 'en-us'
USE_I18N = True

LANGUAGES = [
    ('en', 'English'),
    ('th', 'ไทย'),
    ('ru', 'Русский'),
    ('zh', '中文'),
]

LOCALE_PATHS = [
    BASE_DIR / 'locale',
]
```

## Translation Management Script

The project includes a unified translation management script at `scripts/manage_translations.py`.

### Available Commands

```bash
# Show translation statistics
python scripts/manage_translations.py stats

# Fill in missing translations from dictionary
python scripts/manage_translations.py translate

# Compile .po files to .mo files
python scripts/manage_translations.py compile

# Extract new translatable strings from source code
python scripts/manage_translations.py extract

# Run all commands in sequence (extract, translate, compile)
python scripts/manage_translations.py all

# Test that translations are working
python scripts/manage_translations.py test
```

### Typical Workflow

1. **After adding new translatable strings:**
   ```bash
   python scripts/manage_translations.py extract
   python scripts/manage_translations.py translate
   python scripts/manage_translations.py compile
   ```

2. **Or use the all-in-one command:**
   ```bash
   python scripts/manage_translations.py all
   ```

3. **Restart the Django server** to see the changes.

## Marking Strings for Translation

### In Python Code

```python
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as _

# Simple translation
message = _("Hello, World!")

# In model fields (use gettext_lazy)
class Property(models.Model):
    title = models.CharField(_("Title"), max_length=200)
```

### In Django Templates

```html
{% load i18n %}

<!-- Simple translation -->
<h1>{% trans "Welcome" %}</h1>

<!-- Translation with variables -->
{% blocktrans %}Hello, {{ username }}!{% endblocktrans %}

<!-- Translation with context -->
{% trans "Home" context "navigation" %}
```

### In JavaScript

For JavaScript translations, use Django's JavaScript catalog:

```html
<script src="{% url 'javascript-catalog' %}"></script>
<script>
    const message = gettext("Hello, World!");
</script>
```

## Adding a New Language

### Step 1: Update Django Settings

Add the new language to `LANGUAGES` in `settings.py`:

```python
LANGUAGES = [
    ('en', 'English'),
    ('th', 'ไทย'),
    ('ru', 'Русский'),
    ('zh', '中文'),
    ('ja', '日本語'),  # New language: Japanese
]
```

### Step 2: Create Language Directory

```bash
mkdir -p locale/ja/LC_MESSAGES
```

### Step 3: Extract Messages

```bash
python manage.py makemessages -l ja --ignore=venv/* --ignore=node_modules/*
```

Or use the management script:
```bash
python scripts/manage_translations.py extract
```

### Step 4: Translate the .po File

Edit `locale/ja/LC_MESSAGES/django.po` and add translations:

```po
#: apps/core/views.py:42
msgid "Home"
msgstr "ホーム"

#: apps/core/views.py:45
msgid "Properties"
msgstr "物件"
```

### Step 5: Add Translations to the Script

Add a new translation dictionary to `scripts/manage_translations.py`:

```python
TRANSLATIONS_JA = {
    "Home": "ホーム",
    "Properties": "物件",
    # ... more translations
}
```

And update the `languages` dictionary in the relevant functions.

### Step 6: Compile Messages

```bash
python scripts/manage_translations.py compile
```

### Step 7: Add Language Switcher

Ensure the language switcher in the navbar includes the new language.

## Translation File Format (.po)

The `.po` file format:

```po
# Comment about the translation
#: path/to/file.py:line_number
msgid "Original English text"
msgstr "Translated text"

# Fuzzy entries (need review)
#, fuzzy
msgid "Some text"
msgstr "Possibly incorrect translation"

# Plural forms
msgid "%(count)s item"
msgid_plural "%(count)s items"
msgstr[0] "%(count)s элемент"
msgstr[1] "%(count)s элемента"
msgstr[2] "%(count)s элементов"
```

### Important Notes

- **Empty `msgstr`**: Untranslated entry, will show original English
- **Fuzzy flag**: Translation needs review, won't be used until flag is removed
- **Comments**: Help translators understand context

## Best Practices

### 1. Use Meaningful Keys

```python
# Good
_("Property not found")

# Bad
_("Error 404")
```

### 2. Avoid String Concatenation

```python
# Good
_("Hello, %(name)s!") % {'name': user.name}

# Bad
_("Hello, ") + user.name + _("!")
```

### 3. Provide Context When Needed

```python
# When the same word has different meanings
pgettext("navigation", "Home")  # Home page
pgettext("property", "Home")    # Type of property
```

### 4. Keep Translations Updated

Run the translation workflow after adding new translatable strings:

```bash
python scripts/manage_translations.py all
```

### 5. Test Translations

```bash
python scripts/manage_translations.py test
```

## Troubleshooting

### Translations Not Showing

1. **Check compilation**: Ensure `.mo` files exist and are up-to-date
   ```bash
   python scripts/manage_translations.py compile
   ```

2. **Restart server**: Django caches translations
   ```bash
   python manage.py runserver
   ```

3. **Check language code**: Ensure the language code matches settings

4. **Check fuzzy flags**: Fuzzy entries are not used
   ```bash
   python scripts/manage_translations.py stats
   ```

### Missing Translations

1. **Extract new strings**:
   ```bash
   python scripts/manage_translations.py extract
   ```

2. **Check the .po file** for the missing entry

3. **Add translation** to the dictionary in `manage_translations.py`

4. **Run translate and compile**:
   ```bash
   python scripts/manage_translations.py translate
   python scripts/manage_translations.py compile
   ```

### Encoding Issues

- Always use UTF-8 encoding for `.po` files
- The management script handles encoding automatically

## Language Switching

Users can switch languages via:

1. **URL**: `/set-language/?language=th&next=/`
2. **Session**: Stored in `django_language` session key
3. **Cookie**: `django_language` cookie

The language switcher is implemented in `apps/core/views.py`:

```python
def switch_language(request):
    language_code = request.GET.get('language', 'en')
    if language_code in dict(settings.LANGUAGES).keys():
        translation.activate(language_code)
        request.session['django_language'] = language_code
        # Set cookie...
```

## Mobile App Translations

The mobile app (React Native/Expo) uses a separate translation system. See `mobile/docs/` for mobile-specific internationalization documentation.

## Resources

- [Django Internationalization Documentation](https://docs.djangoproject.com/en/5.2/topics/i18n/)
- [GNU gettext Manual](https://www.gnu.org/software/gettext/manual/gettext.html)
- [polib Documentation](https://polib.readthedocs.io/)
