#!/usr/bin/env python
import os
import sys
from polib import pofile

def compile_po_to_mo(po_file_path, mo_file_path):
    """Compile a .po file to .mo file using polib"""
    try:
        po = pofile(po_file_path)
        po.save_as_mofile(mo_file_path)
        print(f"Successfully compiled {po_file_path} to {mo_file_path}")
        return True
    except Exception as e:
        print(f"Error compiling {po_file_path}: {e}")
        return False

def main():
    """Compile all translation files"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    locale_dir = os.path.join(base_dir, 'locale')
    
    languages = ['ru', 'zh_Hans', 'th']
    
    print("Compiling Translation Files")
    print("=" * 50)
    
    for lang in languages:
        po_file = os.path.join(locale_dir, lang, 'LC_MESSAGES', 'django.po')
        mo_file = os.path.join(locale_dir, lang, 'LC_MESSAGES', 'django.mo')
        
        if os.path.exists(po_file):
            print(f"\nProcessing {lang}...")
            success = compile_po_to_mo(po_file, mo_file)
            if success:
                print(f"[OK] {lang} translations compiled successfully")
            else:
                print(f"[FAIL] Failed to compile {lang} translations")
        else:
            print(f"[MISSING] {lang} .po file not found: {po_file}")
    
    print("\n" + "=" * 50)
    print("Compilation Complete")

if __name__ == "__main__":
    main()
