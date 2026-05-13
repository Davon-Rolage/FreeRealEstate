# Agent Guidelines

## CSP Compliance Rules

This project enforces a strict Content Security Policy (CSP) with no `unsafe-inline` exceptions. All code must comply with these rules.

### Forbidden Patterns

1. **No inline `<script>` blocks** — always use external JS files:
   ```html
   <!-- BAD -->
   <script>
     alert('hello');
   </script>

   <!-- GOOD -->
   <script src="{% static 'js/pages/my-page.js' %}"></script>
   ```

2. **No inline event handlers** — use `data-action` + event delegation:
   ```html
   <!-- BAD -->
   <button onclick="doSomething()">Click</button>

   <!-- GOOD -->
   <button data-action="do-something">Click</button>
   ```
   ```javascript
   // In external JS file
   document.addEventListener('click', function(e) {
       const actionEl = e.target.closest('[data-action]');
       if (!actionEl) return;
       const action = actionEl.dataset.action;
       if (action === 'do-something') doSomething();
   });
   ```

3. **No inline `<style>` blocks** — use external CSS files:
   ```html
   <!-- BAD -->
   <style>.red { color: red; }</style>

   <!-- GOOD -->
   <link rel="stylesheet" href="{% static 'css/pages/my-page.css' %}">
   ```

4. **No `style=` attributes** — use CSS classes:
   ```html
   <!-- BAD -->
   <div style="display: none;">Hidden</div>

   <!-- GOOD -->
   <div class="d-none">Hidden</div>
   ```

5. **No `javascript:` URLs**:
   ```html
   <!-- BAD -->
   <a href="javascript:history.back()">Back</a>

   <!-- GOOD -->
   <a href="#" data-action="go-back">Back</a>
   ```

### Passing Django Data to External JS

Use `data-*` attributes on a container element:

```html
<div id="page-data"
     data-listing-id="{{ listing.id }}"
     data-user-id="{{ request.user.id }}"
     data-is-authenticated="{{ request.user.is_authenticated|yesno:'true,false' }}">
</div>
```

```javascript
const data = document.getElementById('page-data').dataset;
const listingId = data.listingId;  // kebab-case becomes camelCase
```

For complex objects (arrays, dicts), use JSON script blocks:

```html
{{ gallery_images|json_script:"gallery-data" }}
```

```javascript
const configEl = document.getElementById('gallery-data');
const galleryImages = configEl ? JSON.parse(configEl.textContent) : [];
```

### File Organization

- Page-specific JS: `static/js/pages/<page-name>.js`
- Shared components JS: `static/js/components/<component-name>.js`
- Page-specific CSS: `static/css/pages/<page-name>.css`
- Shared component CSS: `static/css/components/<component-name>.css`

### Admin Panel

Avoid inline styles in `format_html()`. Use CSS classes instead:

```python
# BAD
format_html('<span style="color: blue;">{}</span>', count)

# GOOD
format_html('<span class="text-primary">{}</span>', count)
```

### Testing

Run CSP compliance tests to verify no violations exist:

```bash
python -m pytest tests/test_csp_compliance.py -v
```

These tests scan all templates and fail if any inline JS/CSS/event handlers are found.
