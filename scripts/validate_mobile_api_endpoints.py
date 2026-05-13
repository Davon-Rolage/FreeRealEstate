#!/usr/bin/env python
"""
Validate that all API endpoints used by the mobile app are accessible.

This script is run in CI (and can be run locally) to ensure the mobile app's
API contract with the Django backend is intact after any web changes.

Usage:
    python scripts/validate_mobile_api_endpoints.py
"""

import os
import sys

# Add project root to Python path so Django can find the settings module
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

import time
import urllib.request
import urllib.error
import json

# Ensure Django settings are configured
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "FreeRealEstate.test_settings")

import django

django.setup()

from django.contrib.auth import get_user_model
from django.test.utils import setup_test_environment
from django.core.management import call_command

User = get_user_model()

BASE_URL = "http://127.0.0.1:8000"

# Endpoints that should be publicly accessible (no auth required)
PUBLIC_GET_ENDPOINTS = [
    "/properties/api/properties/count/",
    "/properties/api/properties/",
    "/properties/api/properties/recent/",
    "/properties/api/filter-options/",
    "/agents/api/agents/",
    "/search/suggestions/",
]

# Endpoints that require authentication
AUTH_GET_ENDPOINTS = [
    "/accounts/api/profile/",
    "/accounts/api/stats/",
    "/properties/api/properties/favorites/",
    "/properties/api/properties/my-properties/",
    "/agents/api/dashboard/",
]

# Endpoints that accept POST (auth required)
AUTH_POST_ENDPOINTS = [
    "/accounts/api/logout/",
]


def make_request(url, method="GET", headers=None, data=None):
    """Make an HTTP request and return (status_code, response_body)."""
    req = urllib.request.Request(url, method=method)
    if headers:
        for key, value in headers.items():
            req.add_header(key, value)
    if data and method in ("POST", "PUT", "PATCH"):
        req.add_header("Content-Type", "application/json")
        req.data = json.dumps(data).encode("utf-8")

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")
    except Exception as e:
        return 0, str(e)


def main():
    print("=" * 60)
    print("Mobile API Endpoint Validation")
    print("=" * 60)

    # Create a test user for authenticated endpoints
    print("Creating test user...")
    user, created = User.objects.get_or_create(
        username="mobile_test_user",
        defaults={
            "email": "mobile_test@example.com",
            "first_name": "Mobile",
            "last_name": "Test",
        },
    )
    if created:
        user.set_password("testpass123")
        user.save()

    # Create auth token for the user
    from rest_framework.authtoken.models import Token

    token, _ = Token.objects.get_or_create(user=user)
    auth_headers = {
        "Authorization": f"Token {token.key}",
        "Content-Type": "application/json",
    }

    all_passed = True

    # Test public GET endpoints
    print("\n--- Public GET Endpoints ---")
    for endpoint in PUBLIC_GET_ENDPOINTS:
        url = f"{BASE_URL}{endpoint}"
        status, body = make_request(url)
        ok = status in (200, 301, 302)
        symbol = "✓" if ok else "✗"
        print(f"  {symbol} {endpoint} -> {status}")
        if not ok:
            all_passed = False
            print(f"     Response: {body[:200]}")

    # Test authenticated GET endpoints
    print("\n--- Authenticated GET Endpoints ---")
    for endpoint in AUTH_GET_ENDPOINTS:
        url = f"{BASE_URL}{endpoint}"
        status, body = make_request(url, headers=auth_headers)
        ok = status in (200, 301, 302)
        symbol = "✓" if ok else "✗"
        print(f"  {symbol} {endpoint} -> {status}")
        if not ok:
            all_passed = False
            print(f"     Response: {body[:200]}")

    # Test authenticated POST endpoints
    print("\n--- Authenticated POST Endpoints ---")
    for endpoint in AUTH_POST_ENDPOINTS:
        url = f"{BASE_URL}{endpoint}"
        status, body = make_request(url, method="POST", headers=auth_headers)
        # 200/202/204/401 are generally acceptable for logout-like endpoints
        ok = status in (200, 202, 204, 401, 403)
        symbol = "✓" if ok else "✗"
        print(f"  {symbol} {endpoint} -> {status}")
        if not ok:
            all_passed = False
            print(f"     Response: {body[:200]}")

    # Test login endpoint
    print("\n--- Auth Flow Endpoints ---")
    login_url = f"{BASE_URL}/accounts/api/login/"
    status, body = make_request(
        login_url,
        method="POST",
        data={"email_or_username": "mobile_test_user", "password": "testpass123"},
    )
    ok = status == 200
    symbol = "✓" if ok else "✗"
    print(f"  {symbol} POST /accounts/api/login/ -> {status}")
    if not ok:
        all_passed = False
        print(f"     Response: {body[:200]}")

    # Test property detail endpoint (need a property ID)
    print("\n--- Dynamic Endpoints ---")
    listings_url = f"{BASE_URL}/properties/api/properties/"
    status, body = make_request(listings_url)
    if status == 200:
        try:
            data = json.loads(body)
            results = data.get("results", [])
            if results:
                property_id = results[0]["id"]
                detail_url = f"{BASE_URL}/properties/api/properties/{property_id}/"
                status2, body2 = make_request(detail_url, headers=auth_headers)
                ok2 = status2 == 200
                symbol2 = "✓" if ok2 else "✗"
                print(f"  {symbol2} GET /properties/api/properties/{property_id}/ -> {status2}")
                if not ok2:
                    all_passed = False
            else:
                print("  ⚠ No properties found to test detail endpoint")
        except Exception as e:
            print(f"  ✗ Failed to parse listings: {e}")
            all_passed = False
    else:
        print(f"  ✗ Could not fetch listings to test detail endpoint -> {status}")
        all_passed = False

    # Test agent detail endpoint (need an agent ID)
    agents_url = f"{BASE_URL}/agents/api/agents/"
    status, body = make_request(agents_url)
    if status == 200:
        try:
            data = json.loads(body)
            results = data.get("results", [])
            if results:
                agent_id = results[0]["id"]
                detail_url = f"{BASE_URL}/agents/api/agents/{agent_id}/"
                status2, body2 = make_request(detail_url, headers=auth_headers)
                ok2 = status2 == 200
                symbol2 = "✓" if ok2 else "✗"
                print(f"  {symbol2} GET /agents/api/agents/{agent_id}/ -> {status2}")
                if not ok2:
                    all_passed = False
            else:
                print("  ⚠ No agents found to test detail endpoint")
        except Exception as e:
            print(f"  ✗ Failed to parse agents: {e}")
            all_passed = False
    else:
        print(f"  ✗ Could not fetch agents to test detail endpoint -> {status}")
        all_passed = False

    print("\n" + "=" * 60)
    if all_passed:
        print("All mobile API endpoints are accessible ✓")
        return 0
    else:
        print("Some mobile API endpoints FAILED ✗")
        return 1


if __name__ == "__main__":
    sys.exit(main())
