"""
Unified translation management command for the FreeRealEstate project.
Consolidates functionality from various translation scripts.
"""
import os
import sys
import polib
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

# Use Django's BASE_DIR for reliable path resolution
project_root = settings.BASE_DIR
sys.path.insert(0, project_root)

from apps.core.management.translations_data import ALL_TRANSLATIONS


class Command(BaseCommand):
    help = 'Manage translations for the FreeRealEstate project'

    def add_arguments(self, parser):
        parser.add_argument(
            '--operation',
            type=str,
            choices=['add', 'fill', 'update', 'complete', 'stats', 'remove-fuzzy'],
            default='update',
            help='Operation to perform: add (new translations only), fill (missing only), '
                 'update (all translations), complete (fill all missing), '
                 'stats (show coverage), remove-fuzzy (remove fuzzy flags only)'
        )
        parser.add_argument(
            '--languages',
            type=str,
            help='Comma-separated list of language codes (e.g., th,ru,zh_Hans). '
                 'Default: all available languages'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be done without making changes'
        )
        parser.add_argument(
            '--compile',
            action='store_true',
            default=True,
            help='Compile .po files to .mo after updating (default: True)'
        )
        parser.add_argument(
            '--no-compile',
            action='store_true',
            help='Do not compile .po files to .mo after updating'
        )

    def handle(self, *args, **options):
        # Determine which languages to process
        if options['languages']:
            languages = [lang.strip() for lang in options['languages'].split(',')]
        else:
            # Auto-detect available languages
            locale_dir = os.path.join(project_root, 'locale')
            languages = []
            if os.path.exists(locale_dir):
                for item in os.listdir(locale_dir):
                    if os.path.isdir(os.path.join(locale_dir, item)) and item != 'en':
                        # Check if it's zh_Hans or zh
                        if item == 'zh' and 'zh_Hans' in ALL_TRANSLATIONS:
                            languages.append('zh_Hans')
                        else:
                            languages.append(item)
        
        # Validate languages
        for lang in languages:
            if lang not in ALL_TRANSLATIONS:
                raise CommandError(f"Language '{lang}' not found in translations data")
        
        # Handle compile option
        should_compile = options['compile'] and not options['no_compile']
        
        # Execute the operation
        operation = options['operation']
        
        if operation == 'stats':
            self.show_stats(languages)
        elif operation == 'remove-fuzzy':
            self.remove_fuzzy_flags(languages, options['dry_run'], should_compile)
        else:
            self.update_translations(languages, operation, options['dry_run'], should_compile)

    def update_translations(self, languages, operation, dry_run, compile_mo):
        """Update translation files based on the operation type."""
        total_updated = 0
        total_fuzzy_removed = 0
        
        self.stdout.write(self.style.SUCCESS(f"\n{'='*60}"))
        self.stdout.write(self.style.SUCCESS(f"Operation: {operation.upper()}"))
        self.stdout.write(self.style.SUCCESS(f"Languages: {', '.join(languages)}"))
        self.stdout.write(self.style.SUCCESS(f"{'='*60}\n"))
        
        for lang_code in languages:
            # Handle zh vs zh_Hans mapping
            locale_lang = 'zh' if lang_code == 'zh_Hans' else lang_code
            po_path = os.path.join(project_root, 'locale', locale_lang, 'LC_MESSAGES', 'django.po')
            
            if not os.path.exists(po_path):
                self.stdout.write(self.style.WARNING(f"Warning: {po_path} not found, skipping..."))
                continue
            
            self.stdout.write(f"\nProcessing {lang_code}...")
            
            if dry_run:
                self.stdout.write(self.style.WARNING("  DRY RUN - No changes will be made"))
            
            try:
                po = polib.pofile(po_path)
                updated = 0
                fuzzy_removed = 0
                translations = ALL_TRANSLATIONS[lang_code]
                
                for entry in po:
                    if entry.msgid in translations:
                        should_update = False
                        
                        if operation == 'add':
                            # Only add if translation is empty
                            if not entry.msgstr or entry.msgstr == "":
                                should_update = True
                        elif operation == 'fill':
                            # Fill missing translations
                            if not entry.msgstr or entry.msgstr == "":
                                should_update = True
                            # Also remove fuzzy flag if present
                            if 'fuzzy' in entry.flags:
                                entry.flags.remove('fuzzy')
                                fuzzy_removed += 1
                        elif operation == 'update' or operation == 'complete':
                            # Update if empty, fuzzy, or different
                            if not entry.msgstr or 'fuzzy' in entry.flags or entry.msgstr != translations[entry.msgid]:
                                should_update = True
                        
                        if should_update and not dry_run:
                            entry.msgstr = translations[entry.msgid]
                            if 'fuzzy' in entry.flags:
                                entry.flags.remove('fuzzy')
                                fuzzy_removed += 1
                            updated += 1
                        elif should_update and dry_run:
                            updated += 1
                
                # For complete operation, also remove fuzzy flags from translated entries
                if operation == 'complete':
                    for entry in po.fuzzy_entries():
                        if entry.msgstr and entry.msgstr != "" and not dry_run:
                            entry.flags.remove('fuzzy')
                            fuzzy_removed += 1
                        elif entry.msgstr and entry.msgstr != "" and dry_run:
                            fuzzy_removed += 1
                
                if not dry_run and (updated > 0 or fuzzy_removed > 0):
                    po.save()
                    self.stdout.write(self.style.SUCCESS(f"  Updated {updated} entries"))
                    if fuzzy_removed > 0:
                        self.stdout.write(self.style.SUCCESS(f"  Removed {fuzzy_removed} fuzzy flags"))
                    
                    # Compile to .mo file
                    if compile_mo:
                        mo_path = po_path.replace('.po', '.mo')
                        po.save_as_mofile(mo_path)
                        self.stdout.write(self.style.SUCCESS(f"  Compiled {mo_path}"))
                elif dry_run:
                    self.stdout.write(self.style.WARNING(f"  Would update {updated} entries"))
                    if fuzzy_removed > 0:
                        self.stdout.write(self.style.WARNING(f"  Would remove {fuzzy_removed} fuzzy flags"))
                else:
                    self.stdout.write(self.style.SUCCESS("  No updates needed"))
                
                total_updated += updated
                total_fuzzy_removed += fuzzy_removed
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Error processing {lang_code}: {e}"))
        
        self.stdout.write(self.style.SUCCESS(f"\n{'='*60}"))
        if dry_run:
            self.stdout.write(self.style.WARNING(f"DRY RUN - Would update {total_updated} entries total"))
            if total_fuzzy_removed > 0:
                self.stdout.write(self.style.WARNING(f"Would remove {total_fuzzy_removed} fuzzy flags total"))
        else:
            self.stdout.write(self.style.SUCCESS(f"Total entries updated: {total_updated}"))
            if total_fuzzy_removed > 0:
                self.stdout.write(self.style.SUCCESS(f"Total fuzzy flags removed: {total_fuzzy_removed}"))
        self.stdout.write(self.style.SUCCESS(f"{'='*60}"))
        
        if not dry_run:
            self.stdout.write("\nDone! Restart your Django server to see the changes.")

    def remove_fuzzy_flags(self, languages, dry_run, compile_mo):
        """Remove fuzzy flags from all entries that have translations."""
        total_fuzzy_removed = 0
        
        self.stdout.write(self.style.SUCCESS(f"\n{'='*60}"))
        self.stdout.write(self.style.SUCCESS("Operation: REMOVE FUZZY FLAGS"))
        self.stdout.write(self.style.SUCCESS(f"Languages: {', '.join(languages)}"))
        self.stdout.write(self.style.SUCCESS(f"{'='*60}\n"))
        
        for lang_code in languages:
            locale_lang = 'zh' if lang_code == 'zh_Hans' else lang_code
            po_path = os.path.join(project_root, 'locale', locale_lang, 'LC_MESSAGES', 'django.po')
            
            if not os.path.exists(po_path):
                self.stdout.write(self.style.WARNING(f"Warning: {po_path} not found, skipping..."))
                continue
            
            self.stdout.write(f"\nProcessing {lang_code}...")
            
            if dry_run:
                self.stdout.write(self.style.WARNING("  DRY RUN - No changes will be made"))
            
            try:
                po = polib.pofile(po_path)
                fuzzy_removed = 0
                
                for entry in po.fuzzy_entries():
                    if entry.msgstr and entry.msgstr != "":
                        if not dry_run:
                            entry.flags.remove('fuzzy')
                            fuzzy_removed += 1
                        else:
                            fuzzy_removed += 1
                
                if not dry_run and fuzzy_removed > 0:
                    po.save()
                    self.stdout.write(self.style.SUCCESS(f"  Removed {fuzzy_removed} fuzzy flags"))
                    
                    if compile_mo:
                        mo_path = po_path.replace('.po', '.mo')
                        po.save_as_mofile(mo_path)
                        self.stdout.write(self.style.SUCCESS(f"  Compiled {mo_path}"))
                elif dry_run:
                    self.stdout.write(self.style.WARNING(f"  Would remove {fuzzy_removed} fuzzy flags"))
                else:
                    self.stdout.write(self.style.SUCCESS("  No fuzzy flags to remove"))
                
                total_fuzzy_removed += fuzzy_removed
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Error processing {lang_code}: {e}"))
        
        self.stdout.write(self.style.SUCCESS(f"\n{'='*60}"))
        if dry_run:
            self.stdout.write(self.style.WARNING(f"DRY RUN - Would remove {total_fuzzy_removed} fuzzy flags total"))
        else:
            self.stdout.write(self.style.SUCCESS(f"Total fuzzy flags removed: {total_fuzzy_removed}"))
        self.stdout.write(self.style.SUCCESS(f"{'='*60}"))

    def show_stats(self, languages):
        """Show translation statistics for each language."""
        self.stdout.write(self.style.SUCCESS(f"\n{'='*60}"))
        self.stdout.write(self.style.SUCCESS("TRANSLATION STATISTICS"))
        self.stdout.write(self.style.SUCCESS(f"{'='*60}\n"))
        
        for lang_code in languages:
            locale_lang = 'zh' if lang_code == 'zh_Hans' else lang_code
            po_path = os.path.join(project_root, 'locale', locale_lang, 'LC_MESSAGES', 'django.po')
            
            if not os.path.exists(po_path):
                self.stdout.write(self.style.WARNING(f"Warning: {po_path} not found"))
                continue
            
            try:
                po = polib.pofile(po_path)
                total = len(po)
                translated = len([e for e in po if e.msgstr and e.msgstr != "" and 'fuzzy' not in e.flags])
                fuzzy = len([e for e in po if 'fuzzy' in e.flags])
                untranslated = total - translated - fuzzy
                
                # Calculate percentage
                translated_pct = (translated / total * 100) if total > 0 else 0
                
                self.stdout.write(f"\n{lang_code.upper()}:")
                self.stdout.write(f"  Total entries: {total}")
                self.stdout.write(self.style.SUCCESS(f"  Translated: {translated} ({translated_pct:.1f}%)"))
                if fuzzy > 0:
                    self.stdout.write(self.style.WARNING(f"  Fuzzy: {fuzzy}"))
                if untranslated > 0:
                    self.stdout.write(self.style.ERROR(f"  Untranslated: {untranslated}"))
                
                # Show available translations count
                available_translations = len(ALL_TRANSLATIONS[lang_code])
                self.stdout.write(f"  Available in data: {available_translations} translations")
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Error processing {lang_code}: {e}"))
        
        self.stdout.write(self.style.SUCCESS(f"\n{'='*60}"))
