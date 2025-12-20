# Monorepo Setup Guide: Django + React Native

This guide explains how to structure a single Git repository containing both your Django backend and React Native mobile app.

## Recommended Structure

```
frealestate-monorepo/
├── backend/          # Django project
│   ├── FreeRealEstate/
│   ├── apps/
│   ├── static/
│   ├── templates/
│   ├── requirements.txt
│   └── manage.py
├── mobile/           # React Native project
│   ├── app/
│   ├── components/
│   ├── assets/
│   ├── package.json
│   └── app.json
├── docs/             # Shared documentation
│   ├── api/
│   └── deployment/
├── scripts/          # Cross-project utilities
│   ├── deploy.sh
│   └── sync-api.sh
├── .gitignore
├── README.md
└── docker-compose.yml  # If using Docker
```

## Migration Options

### Option 1: Use Django Project as Base (Recommended)
If your Django project is already in production:

```bash
# 1. Navigate to your Django project root
cd C:\Users\nebula\PycharmProjects\FreeRealEstate

# 2. Create mobile directory
mkdir mobile

# 3. Copy React Native files into mobile folder
# (Copy all contents from FreeRealEstateMobile into mobile/)

# 4. Add to Git
git add mobile/
git commit -m "Add React Native mobile app to monorepo"
```

### Option 2: Fresh Repository
If starting fresh or prefer clean slate:

```bash
# 1. Create new directory
mkdir frealestate-monorepo
cd frealestate-monorepo

# 2. Initialize Git
git init

# 3. Create structure
mkdir backend mobile docs scripts

# 4. Copy projects into respective folders
# Copy Django files into backend/
# Copy React Native files into mobile/

# 5. Initial commit
git add .
git commit -m "Initial monorepo setup"
```

## .gitignore Configuration

Create a root-level `.gitignore` that handles both projects:

```gitignore
# Python/Django ignores
backend/__pycache__/
backend/*.pyc
backend/.Python
backend/env/
backend/venv/
backend/.env
backend/db.sqlite3
backend/media/
backend/staticfiles/
backend/local_settings.py

# React Native ignores
mobile/node_modules/
mobile/.expo/
mobile/dist/
mobile/build/
mobile/.web-build/
mobile/.DS_Store
mobile/*.log
mobile/npm-debug.*
mobile/yarn-debug.*
mobile/yarn-error.*

# IDE ignores
.vscode/
../.idea/
*.swp
*.swo

# OS ignores
.DS_Store
Thumbs.db

# Common ignores
.env
.env.local
.env.development.local
.env.test.local
.env.production.local
logs/
*.log
```

## CI/CD Workflow

Create `.github/workflows/ci.yml`:

```yaml
name: CI
on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main, develop]

jobs:
  backend:
    runs-on: ubuntu-latest
    if: contains(github.event.head_commit.modified, 'backend/') || github.event_name == 'pull_request'
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
      - name: Run tests
        run: |
          cd backend
          python run_tests.py

  mobile:
    runs-on: ubuntu-latest
    if: contains(github.event.head_commit.modified, 'mobile/') || github.event_name == 'pull_request'
    steps:
      - uses: actions/checkout@v3
      - name: Set up Node
        uses: actions/setup-node@v3
        with:
          node-version: '18'
      - name: Install dependencies
        run: |
          cd mobile
          npm install
      - name: Run tests
        run: |
          cd mobile
          npm test
```

## Development Workflow

### Branching Strategy
- `main` - Production-ready code
- `develop` - Integration branch for features
- `feature/backend-*` - Backend-specific features
- `feature/mobile-*` - Mobile-specific features
- `feature/integration-*` - Features requiring both backend and mobile changes

### Daily Development
```bash
# Create feature branch
git checkout -b feature/mobile-auth

# Work on your feature
# Make changes to backend/ and/or mobile/

# Commit changes
git add .
git commit -m "Implement mobile authentication"

# Push and create PR
git push origin feature/mobile-auth
```

## Root-level README.md Template

```markdown
# FreeRealEstate Monorepo

A full-stack real estate platform with Django backend and React Native mobile app.

## Structure
- `backend/` - Django REST API
- `mobile/` - React Native app
- `docs/` - Shared documentation
- `scripts/` - Utility scripts

## Quick Start
### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

### Mobile
```bash
cd mobile
npm install
npx expo start
```

## API Documentation
API documentation is available in `docs/api/` or at `/api/docs/` when running the backend.

## Deployment
- Backend: Deployed to [your-server]
- Mobile: Available on [App Store/Play Store]

## Contributing
1. Create a feature branch from `develop`
2. Make your changes
3. Ensure all tests pass
4. Submit a pull request
```

## Best Practices

1. **Keep API contracts in sync**: Store OpenAPI specs in `docs/api/`
2. **Separate deployments**: Deploy backend and mobile independently
3. **Use path-based CI**: Only run relevant tests based on changed files
4. **Shared utilities**: Keep common code in `scripts/` or `docs/`
5. **Environment variables**: Use `.env` files in each project directory

## Migration Checklist

- [ ] Choose migration option (1 or 2)
- [ ] Create directory structure
- [ ] Move/copy project files
- [ ] Update .gitignore
- [ ] Create/update README.md
- [ ] Set up CI/CD if needed
- [ ] Update deployment scripts
- [ ] Test both projects locally
- [ ] Push to remote repository
- [ ] Update team documentation
