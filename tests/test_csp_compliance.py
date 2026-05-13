"""
CSP Compliance Tests

These tests scan all HTML templates for Content Security Policy violations.
Any violation will cause the test to fail, preventing regressions.
"""
import re
from pathlib import Path

from django.test import TestCase


class CSPComplianceTests(TestCase):
    """Ensure no inline JS/CSS in templates."""

    TEMPLATES_DIR = Path(__file__).parent.parent / 'templates'

    # Patterns that indicate CSP violations
    INLINE_SCRIPT_PATTERN = re.compile(r'<script\b[^>]*>(?!\s*</script>)', re.IGNORECASE)
    EVENT_HANDLER_PATTERN = re.compile(
        r'\s(on\w+)\s*=\s*["\']',
        re.IGNORECASE
    )
    JAVASCRIPT_URL_PATTERN = re.compile(
        r'\bhref\s*=\s*["\']\s*javascript:',
        re.IGNORECASE
    )
    STYLE_ATTR_PATTERN = re.compile(r'\sstyle\s*=\s*["\']', re.IGNORECASE)
    STYLE_TAG_PATTERN = re.compile(r'<style\b', re.IGNORECASE)

    # Email templates are exempt from CSP (emails use their own rendering)
    EXEMPT_DIRS = {'email', 'emails'}

    def _get_template_files(self):
        """Yield all template HTML files that should be checked."""
        for path in self.TEMPLATES_DIR.rglob('*.html'):
            # Skip email templates
            if any(part in self.EXEMPT_DIRS for part in path.parts):
                continue
            yield path

    def _read_template(self, path):
        """Read template content, stripping Django template tags for cleaner checks."""
        return path.read_text(encoding='utf-8')

    def test_no_inline_scripts(self):
        """All <script> tags must have src attribute (no inline script blocks)."""
        violations = []
        for path in self._get_template_files():
            content = self._read_template(path)
            for match in self.INLINE_SCRIPT_PATTERN.finditer(content):
                # Check if it's actually an inline script (not just an empty tag or type="application/json")
                tag_end = content.find('>', match.start())
                tag = content[match.start():tag_end + 1]
                if 'src=' in tag.lower():
                    continue
                if 'type=' in tag.lower() and 'application/json' in tag.lower():
                    continue
                line_num = content[:match.start()].count('\n') + 1
                violations.append(f"{path.relative_to(self.TEMPLATES_DIR)}:{line_num}: {tag.strip()}")

        if violations:
            self.fail(
                "Inline <script> blocks found (CSP violation). "
                "Extract to external JS files:\n" + "\n".join(violations)
            )

    def test_no_inline_event_handlers(self):
        """No onclick, onchange, onsubmit, etc. in templates."""
        violations = []
        for path in self._get_template_files():
            content = self._read_template(path)
            for match in self.EVENT_HANDLER_PATTERN.finditer(content):
                line_num = content[:match.start()].count('\n') + 1
                handler = match.group(1).lower()
                violations.append(
                    f"{path.relative_to(self.TEMPLATES_DIR)}:{line_num}: {handler}="
                )

        if violations:
            self.fail(
                "Inline event handlers found (CSP violation). "
                "Use data-action attributes + external JS:\n" + "\n".join(violations)
            )

    def test_no_javascript_urls(self):
        """No href=\"javascript:...\" in templates."""
        violations = []
        for path in self._get_template_files():
            content = self._read_template(path)
            for match in self.JAVASCRIPT_URL_PATTERN.finditer(content):
                line_num = content[:match.start()].count('\n') + 1
                violations.append(
                    f"{path.relative_to(self.TEMPLATES_DIR)}:{line_num}"
                )

        if violations:
            self.fail(
                "javascript: URLs found (CSP violation). "
                "Use data-action + external JS:\n" + "\n".join(violations)
            )

    def test_no_inline_style_tags(self):
        """No <style> tags in templates (except emails)."""
        violations = []
        for path in self._get_template_files():
            content = self._read_template(path)
            for match in self.STYLE_TAG_PATTERN.finditer(content):
                line_num = content[:match.start()].count('\n') + 1
                violations.append(
                    f"{path.relative_to(self.TEMPLATES_DIR)}:{line_num}"
                )

        if violations:
            self.fail(
                "Inline <style> tags found (CSP violation). "
                "Extract to external CSS files:\n" + "\n".join(violations)
            )

    def test_no_inline_style_attributes(self):
        """No style= attributes in templates."""
        violations = []
        for path in self._get_template_files():
            content = self._read_template(path)
            for match in self.STYLE_ATTR_PATTERN.finditer(content):
                line_num = content[:match.start()].count('\n') + 1
                violations.append(
                    f"{path.relative_to(self.TEMPLATES_DIR)}:{line_num}"
                )

        if violations:
            self.fail(
                "Inline style= attributes found (CSP violation). "
                "Use CSS classes:\n" + "\n".join(violations)
            )
