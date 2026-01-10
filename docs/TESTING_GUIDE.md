from apps.core.models import Listing

# Testing Guide for FreeRealEstate

This guide covers how to run, write, and maintain tests for the FreeRealEstate Django + React Native application.

## Table of Contents

1. [Overview](#overview)
2. [Backend Testing (Django)](#backend-testing-django)
3. [Frontend Testing (React Native)](#frontend-testing-react-native)
4. [Test Coverage](#test-coverage)
5. [CI/CD Integration](#cicd-integration)
6. [Best Practices](#best-practices)
7. [Troubleshooting](#troubleshooting)

## Overview

The project uses a comprehensive testing strategy:

- **Backend**: Django's test framework with pytest for enhanced functionality
- **Frontend**: Jest with React Native Testing Library
- **Coverage**: Minimum 80% code coverage required
- **CI**: Automated testing on GitHub Actions

## Backend Testing (Django)

### Running Tests

#### Quick Start

```powershell
# Run all tests without parallelism (fastest for small changes)
docker-compose exec web python manage.py run_tests

# Run tests with parallel execution (recommended for full test suite)
docker-compose exec web python manage.py run_tests --parallel 4

# Run tests with parallel execution using the convenience script
python run_all_tests.py backend --parallel 4

# Keep database between runs for faster development
docker-compose exec web python manage.py run_tests --keepdb
```

#### Running Tests in Docker vs Locally

**Docker (Recommended)**: 
- Use `docker-compose exec web python manage.py run_tests`
- Ensures consistent environment with PostgreSQL
- Required for parallel testing

**Local**: 
- Use `python manage.py run_tests` (limited to single worker)
- Requires Django and PostgreSQL installed locally
- Cannot use parallel execution due to multiprocessing limitations on Windows

#### Parallel Testing

```powershell
# Run with 4 parallel processes (optimal for most systems)
docker-compose exec web python manage.py run_tests --parallel 4

# Run with 2 processes for slower systems
docker-compose exec web python manage.py run_tests --parallel 2

# Keep database for faster repeated runs
docker-compose exec web python manage.py run_tests --parallel 4 --keepdb

# Run tests in reverse order (useful for finding dependency issues)
docker-compose exec web python manage.py run_tests --parallel 4 --reverse
```

#### Run Specific Tests
```powershell
# Run tests for a specific app
docker-compose exec web python manage.py run_tests tests.test_accounts_django

# Run tests for a specific class
docker-compose exec web python manage.py run_tests tests.test_accounts_django.UserModelTest

# Run a specific test method
docker-compose exec web python manage.py run_tests tests.test_accounts_django.UserModelTest.test_user_creation

# Run specific tests with parallel execution
docker-compose exec web python manage.py run_tests tests.test_accounts_django --parallel 2
```

#### Using the Convenience Script

The `run_all_tests.py` script provides a convenient way to run tests:

```powershell
# Run all backend and frontend tests
python run_all_tests.py

# Run only backend tests
python run_all_tests.py backend

# Run only frontend tests
python run_all_tests.py frontend

# Run with custom parallel workers
python run_all_tests.py backend --parallel 8

# Keep database and run with debug mode
python run_all_tests.py backend --keepdb --debug
```

#### Test Configuration

The custom test runner (`run_tests.py`) includes these features:
- Uses `FreeRealEstate.test_settings` for optimized test performance
- Supports parallel execution with `--parallel N`
- Database preservation with `--keepdb`
- Debug mode with `--debug-mode`
- Reverse execution order with `--reverse`

#### Run Tests by Marker
```powershell
# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration

# Run only WebSocket tests
pytest -m websocket

# Run only slow tests
pytest -m slow
```

### Test Structure

```
tests/
├── __init__.py
├── factories.py              # Factory Boy factories for test data
├── factories_agents.py       # Agent-specific factories
├── factories_core.py         # Core model factories
├── factories_messaging.py    # Messaging factories
├── factories_other.py        # Other model factories
├── test_accounts_django.py   # Django model tests for accounts
├── test_accounts_views.py    # API view tests for accounts
├── test_agents_django.py     # Django model tests for agents
├── test_core_django.py       # Django model tests for core
├── test_favorites_django.py  # Django model tests for favorites
├── test_listings_django.py   # Django model tests for listings
├── test_listings_views.py    # API view tests for listings
├── test_messaging_django.py  # Django model tests for messaging
├── test_notifications_django.py # Django model tests for notifications
├── test_search_django.py     # Django model and view tests for search
└── translations/             # Translation tests
```

### Writing Django Tests

#### Model Tests
```python
from django.test import TestCase
from tests.factories import UserFactory

class UserModelTest(TestCase):
    def setUp(self):
        self.user = UserFactory()
    
    def test_user_creation(self):
        self.assertEqual(self.user.email, self.user.username)
        self.assertTrue(self.user.check_password("testpass123"))
```

#### API Tests
```python
from rest_framework.test import APITestCase
from rest_framework import status
from tests.factories import PropertyFactory, AgentUserFactory

class PropertyViewTest(APITestCase):
    def setUp(self):
        self.agent = AgentUserFactory()
        self.property = PropertyFactory()
        self.client.force_authenticate(user=self.agent)
    
    def test_property_list(self):
        url = reverse('property-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
```

#### Skipping Tests

Use the `@unittest.skip` decorator to skip tests that are not working or not relevant:

```python
import unittest
from django.test import TestCase

class ExampleTest(TestCase):
    @unittest.skip("Skipping this test - feature not implemented yet")
    def test_unimplemented_feature(self):
        pass
    
    @unittest.skip("Skipping due to missing template")
    def test_template_view(self):
        pass
    
    # Skip entire test class
@unittest.skip("Skipping PropertyModelMethodsTest - methods don't exist on model")
class PropertyModelMethodsTest(TestCase):
    def test_some_method(self):
        pass
```

#### Using Factories
```python
from tests.factories import ListingFactory, AmenityFactory

# Create a single property
property = ListingFactory()

# Create with custom fields
property = ListingFactory(
    title="Custom Title",
    price=500000
)

# Create with relationships
amenity = AmenityFactory()
property = ListingFactory(amenities=[amenity])
```

#### Recent Test Updates

The following changes have been made to fix test issues:

1. **API Response Structure**: Tests updated to handle paginated API responses:
   ```python
   # Old: response.json() returns list
   # New: response.json() returns dict with 'results' key
   data = response.json()
   results = data['results']
   ```

2. **Field Name Updates**: Updated field references to match actual models:
   - `owner` → `user`
   - `price` → `sale_price`
   - `area` → `square_meters`

3. **API Parameter Names**: Fixed filter parameters:
   - `property_type` → `property_types`
   - `search` → `keywords`
   - Removed unsupported filters like `featured`

4. **Authentication**: Updated test authentication:
   - Use `TestCase` with `force_login()` for Django views
   - Use `APITestCase` with `force_authenticate()` for API views

5. **Factory Fixes**: Fixed SavedSearchFactory to store dictionary instead of JSON string

### Test Settings

Tests use `FreeRealEstate.test_settings` which includes:
- In-memory SQLite database
- Disabled migrations for speed
- Test-specific email backend
- Celery tasks executed synchronously
- Reduced logging

## Frontend Testing (React Native)

### Prerequisites

**Node.js Version Requirement**: React Native/Expo testing requires **Node.js v20 LTS**. 
- Node.js v24+ is not yet supported by React Native testing tools
- Use nvm (Node Version Manager) to switch between versions safely

#### Installing Node.js v20 with nvm

1. **Install nvm-windows** (if not already installed):
   ```powershell
   winget install CoreyButler.NVMforWindows
   ```

2. **Restart your terminal** for nvm to be recognized

3. **Install and use Node.js v20**:
   ```powershell
   nvm install 20.18.0
   nvm use 20.18.0
   ```

4. **Verify installation**:
   ```powershell
   node -v  # Should show v20.18.0
   npm -v
   ```

### Installation

First, install the testing dependencies with Node.js v20 active:

```powershell
cd mobile
# Clean any existing Node v24 artifacts
rmdir /s node_modules
del package-lock.json

# Install dependencies
npm install --legacy-peer-deps
```

The required testing dependencies are already included in `package.json`:
- `jest` - Test runner
- `jest-expo` - Expo Jest preset
- `@testing-library/react-native` - React Native testing utilities
- `@testing-library/jest-native` - Additional Jest matchers
- `@testing-library/user-event` - User interaction simulation

### Running Tests

```powershell
# Run all tests
npm test

# Run tests in watch mode
npm test -- --watch

# Run tests with coverage
npm test -- --coverage

# Run specific test file
npm test PropertyList.test.tsx

# Run tests matching a pattern
npm test -- --testNamePattern="renders"
```

### Test Structure

```
mobile/
├── jest.config.js          # Jest configuration
├── jest.setup.js          # Test setup and mocks
└── components/
    └── __tests__/
        ├── PropertyList.test.tsx
        └── PropertyFilter.test.tsx
```

### Writing React Native Tests

#### Component Testing
```typescript
import React from 'react';
import { render, fireEvent, waitFor } from '@testing-library/react-native';
import { PropertyList } from '../PropertyList';

describe('PropertyList Component', () => {
  it('renders property list when data is loaded', async () => {
    const { getByTestId } = render(<PropertyList />);
    
    await waitFor(() => {
      expect(getByTestId('property-list')).toBeTruthy();
    });
  });
  
  it('handles pull to refresh', async () => {
    const { getByTestId } = render(<PropertyList />);
    
    const refreshControl = getByTestId('refresh-control');
    fireEvent(refreshControl, 'refresh');
    
    // Assert refresh behavior
  });
});
```

#### Mocking API Calls
```typescript
// Mock the API module
jest.mock('../config/api', () => ({
  fetchProperties: jest.fn(),
  toggleFavorite: jest.fn(),
}));

// In your test
const { fetchProperties } = require('../config/api');
fetchProperties.mockResolvedValue(mockProperties);
```

#### Mocking Expo Modules
The `jest.setup.js` file includes mocks for common Expo modules:
- `expo-font`
- `expo-asset`
- `expo-constants`
- `expo-linking`
- `expo-web-browser`

## Test Coverage

### Backend Coverage

Coverage is configured in `pytest.ini`:
- Minimum 80% coverage required
- HTML report generated in `htmlcov/`
- Terminal report shows missing lines

View coverage report:
```powershell
# After running tests
open htmlcov/index.html  # On Windows: start htmlcov/index.html
```

### Frontend Coverage

Coverage reports are generated in `mobile/coverage/`:
```powershell
npm test -- --coverage
```

## CI/CD Integration

The GitHub Actions workflow (`.github/workflows/test.yml`) runs:

1. **Backend Tests**:
   - PostgreSQL and Redis services
   - Parallel test execution
   - Coverage reporting to Codecov

2. **Frontend Tests**:
   - ESLint checking
   - TypeScript compilation
   - Jest tests with coverage

3. **Integration Tests**:
   - API endpoint testing
   - WebSocket testing

### Running Tests Locally as CI

```powershell
# Backend
docker-compose -f docker-compose.test.yml up --abort-on-container-exit

# Frontend
cd mobile
npm run lint
npx tsc --noEmit
npm test -- --coverage --watchAll=false
```

## Best Practices

### Backend

1. **Use Factories**: Always use Factory Boy for test data
2. **One Assertion Per Test**: Keep tests focused
3. **Descriptive Names**: Test names should describe the scenario
4. **Test All Paths**: Cover happy path, edge cases, and error conditions
5. **Mock External Services**: Use `@patch` for external APIs
6. **Clean Up**: Use `tearDown` for cleanup if needed

```python
# Good test name
def test_property_price_validation_fails_with_negative_value(self):

# Bad test name
def test_property_1(self):
```

### Frontend

1. **Test User Behavior**: Test what users see and do
2. **Accessibility**: Use getByRole, getByLabelText when possible
3. **Async Testing**: Use waitFor for async operations
4. **Mock Proprietary Modules**: Mock all native modules
5. **Component Isolation**: Test components in isolation

```typescript
// Good - testing user behavior
fireEvent.press(userEvent.getByRole('button', { name: 'Submit' }));

// Bad - testing implementation
expect(component.state().isLoading).toBe(false);
```

### General

1. **Run Tests Frequently**: Run tests after each significant change
2. **Maintain Coverage**: Don't let coverage drop below 80%
3. **Fix Failures Promptly**: Address test failures immediately
4. **Document Complex Tests**: Add comments for complex test scenarios

## Troubleshooting

### Common Issues

#### Backend Tests

1. **Database Errors**:
   ```powershell
   # Recreate test database
   docker-compose exec web python manage.py run_tests --parallel=1 --keepdb=False
   ```

2. **Parallel Test Execution Fails**:
   ```powershell
   # If parallel tests fail with connection errors:
   # 1. Ensure PostgreSQL container is running
   docker-compose ps postgres
   
   # 2. Use single worker for debugging
   docker-compose exec web python manage.py run_tests --parallel 1
   
   # 3. Run with --keepdb to avoid database creation issues
   docker-compose exec web python manage.py run_tests --parallel 4 --keepdb
   ```

3. **GDAL Library Errors**:
   ```powershell
   # If you encounter GDAL library errors:
   # 1. Rebuild the Docker container with --no-cache
   docker-compose build --no-cache web
   
   # 2. Tests have been updated to avoid GIS dependencies
   # Skip problematic tests temporarily with pytest markers
   ```

4. **Import Errors**:
   - Ensure `DJANGO_SETTINGS_MODULE` is set to `FreeRealEstate.test_settings`
   - Check all test imports are correct
   - Remove any `django.contrib.gis` imports unless needed

5. **Factory Errors**:
   - Verify related factories exist
   - Check foreign key relationships
   - Ensure model references match actual models (e.g., Listing vs Property)

#### Frontend Tests

1. **Module Not Found**:
   - Check jest.config.js moduleNameMapping
   - Verify import paths in test files

2. **Expo Module Errors**:
   - Add mock to jest.setup.js
   - Ensure expo modules are properly mocked

3. **Async Test Timeouts**:
   - Increase timeout in waitFor
   - Check for unresolved promises

### Debugging Tests

#### Backend
```powershell
# Run with verbose output
python manage.py run_tests --verbosity=2

# Stop on first failure
python manage.py run_tests --failfast

# Run with debugger
python manage.py run_tests --pdb
```

#### Frontend
```powershell
# Run with node inspector
node --inspect-brk node_modules/.bin/jest --runInBand

# Update snapshots
npm test -- --updateSnapshot
```

### Performance Tips

1. **Use --keepdb** for faster test runs during development
2. **Parallel execution** for large test suites
3. **Selective testing** - only run relevant tests
4. **Avoid unnecessary database hits** in tests

## Additional Resources

- [Django Testing Documentation](https://docs.djangoproject.com/en/stable/topics/testing/)
- [pytest-django Documentation](https://pytest-django.readthedocs.io/)
- [React Native Testing Library](https://callstack.github.io/react-native-testing-library/)
- [Jest Documentation](https://jestjs.io/docs/getting-started)
- [Factory Boy Documentation](https://factoryboy.readthedocs.io/)

## Contributing

When adding new features:

1. Write tests before or alongside code
2. Ensure all tests pass
3. Maintain coverage above 80%
4. Add factories for new models
5. Update this documentation if needed

Remember: Tests are code that protects your code. Invest in them!
