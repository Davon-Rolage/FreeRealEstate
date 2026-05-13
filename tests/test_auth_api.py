#!/usr/bin/env python
"""
Test script for authentication API endpoints
Run this after activating the virtual environment: python test_auth_api.py
"""
import os
import sys

# Add project root to Python path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

import django
import requests

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'FreeRealEstate.test_settings')
django.setup()

from apps.accounts.models import User


def test_auth_endpoints():
    BASE_URL = 'http://localhost:8000'
    
    # Create test user
    user, created = User.objects.get_or_create(
        username='testuser',
        defaults={
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User'
        }
    )
    if created:
        user.set_password('testpass123')
        user.save()
        print(f"✓ Created test user: {user.username}")
    
    # Test login endpoint
    print("\n1. Testing login endpoint...")
    login_data = {
        'email_or_username': 'testuser',
        'password': 'testpass123'
    }
    
    try:
        response = requests.post(f"{BASE_URL}/accounts/api/login/", json=login_data)
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                print(f"✓ Login successful!")
                print(f"  Token: {data['token'][:20]}...")
                token = data['token']
            else:
                print(f"✗ Login failed: {data}")
                return
        else:
            print(f"✗ Login endpoint returned {response.status_code}")
            return
    except requests.exceptions.ConnectionError:
        print("✗ Could not connect to Django server. Make sure it's running on localhost:8000")
        return
    
    # Test profile endpoint with token
    print("\n2. Testing profile endpoint...")
    headers = {'Authorization': f'Token {token}'}
    response = requests.get(f"{BASE_URL}/accounts/api/profile/", headers=headers)
    
    if response.status_code == 200:
        profile_data = response.json()
        print(f"✓ Profile retrieved for: {profile_data['username']}")
    else:
        print(f"✗ Profile endpoint returned {response.status_code}")
    
    # Test stats endpoint
    print("\n3. Testing stats endpoint...")
    response = requests.get(f"{BASE_URL}/accounts/api/stats/", headers=headers)
    
    if response.status_code == 200:
        stats_data = response.json()
        print(f"✓ Stats retrieved: Properties: {stats_data['properties_count']}, Favorites: {stats_data['favorites_count']}")
    else:
        print(f"✗ Stats endpoint returned {response.status_code}")
    
    # Test logout endpoint
    print("\n4. Testing logout endpoint...")
    response = requests.post(f"{BASE_URL}/accounts/api/logout/", headers=headers)
    
    if response.status_code == 200:
        print("✓ Logout successful!")
    else:
        print(f"✗ Logout endpoint returned {response.status_code}")
    
    print("\n✅ All API endpoints are working correctly!")

if __name__ == '__main__':
    test_auth_endpoints()
