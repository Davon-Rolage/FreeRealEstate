# Security Policy

## Dependency Scanning

This project uses automated dependency scanning in CI and via Dependabot.

### CI Scans (on every push / PR)
- **Python backend**: `pip-audit` scans `requirements.txt` for known vulnerabilities.
  - High/critical severity thresholds are reported in the Actions log.
- **Mobile frontend**: `npm audit` scans `mobile/package-lock.json`.
  - Moderate+ severity issues fail the build.

### Automated Updates
- **Dependabot** is configured to open PRs weekly for:
  - Python pip packages
  - Mobile npm packages
  - GitHub Actions workflows

### Manual Scan (local)

**Python:**
```bash
pip install pip-audit
pip-audit -r requirements.txt --desc
```

**Mobile:**
```bash
cd mobile
npm audit
```

## Reporting Security Issues

If you discover a security vulnerability, please open a private issue or contact the maintainers directly. Do not disclose vulnerabilities publicly until they have been addressed.
