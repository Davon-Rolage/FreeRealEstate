"""
Validate that all API endpoints used by the mobile app are accessible.

This test runs in CI to ensure the mobile app's API contract with the
Django backend is intact after any web changes.
"""
import json

from django.test import LiveServerTestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token

User = get_user_model()


class MobileApiEndpointTests(LiveServerTestCase):
    """Test all API endpoints consumed by the mobile app."""

    def setUp(self):
        """Create a test user and auth token."""
        self.user = User.objects.create_user(
            username="mobile_test_user",
            email="mobile_test@example.com",
            password="testpass123",
            first_name="Mobile",
            last_name="Test",
        )
        self.token = Token.objects.create(user=self.user)
        self.auth_headers = {
            "Authorization": f"Token {self.token.key}",
            "Content-Type": "application/json",
        }

    def _get(self, url, headers=None, expected_status=200):
        import urllib.request
        req = urllib.request.Request(url, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                return response.status, response.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8")

    def _post(self, url, data=None, headers=None, expected_status=200):
        import urllib.request
        req = urllib.request.Request(url, method="POST", headers=headers or {})
        if data:
            req.add_header("Content-Type", "application/json")
            req.data = json.dumps(data).encode("utf-8")
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                return response.status, response.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8")

    # -------------------------------------------------------------------------
    # Public endpoints
    # -------------------------------------------------------------------------
    def test_property_count_endpoint(self):
        status, body = self._get(f"{self.live_server_url}/properties/api/properties/count/")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertIn("count", data)

    def test_properties_list_endpoint(self):
        status, body = self._get(f"{self.live_server_url}/properties/api/properties/")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertIn("results", data)

    def test_recent_properties_endpoint(self):
        status, body = self._get(f"{self.live_server_url}/properties/api/properties/recent/")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertIn("results", data)

    def test_filter_options_endpoint(self):
        status, body = self._get(f"{self.live_server_url}/properties/api/filter-options/")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertIn("property_types", data)

    def test_agents_list_endpoint(self):
        status, body = self._get(f"{self.live_server_url}/agents/api/agents/")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertIn("results", data)

    def test_search_suggestions_endpoint(self):
        status, body = self._get(f"{self.live_server_url}/search/suggestions/")
        # 200 or 301/302 are acceptable
        self.assertIn(status, [200, 301, 302])

    # -------------------------------------------------------------------------
    # Auth endpoints
    # -------------------------------------------------------------------------
    def test_login_endpoint(self):
        status, body = self._post(
            f"{self.live_server_url}/accounts/api/login/",
            data={"email_or_username": "mobile_test_user", "password": "testpass123"},
        )
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertTrue(data.get("success"))
        self.assertIn("token", data)

    def test_profile_endpoint_authenticated(self):
        status, body = self._get(
            f"{self.live_server_url}/accounts/api/profile/",
            headers=self.auth_headers,
        )
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertEqual(data.get("username"), "mobile_test_user")

    def test_stats_endpoint_authenticated(self):
        status, body = self._get(
            f"{self.live_server_url}/accounts/api/stats/",
            headers=self.auth_headers,
        )
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertIn("properties_count", data)
        self.assertIn("favorites_count", data)

    def test_logout_endpoint_authenticated(self):
        status, body = self._post(
            f"{self.live_server_url}/accounts/api/logout/",
            headers=self.auth_headers,
        )
        # 200/202/204 are all acceptable for logout
        self.assertIn(status, [200, 202, 204])

    # -------------------------------------------------------------------------
    # Authenticated property endpoints
    # -------------------------------------------------------------------------
    def test_favorite_properties_endpoint_authenticated(self):
        status, body = self._get(
            f"{self.live_server_url}/properties/api/properties/favorites/",
            headers=self.auth_headers,
        )
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertIn("results", data)

    def test_my_properties_endpoint_authenticated(self):
        status, body = self._get(
            f"{self.live_server_url}/properties/api/properties/my-properties/",
            headers=self.auth_headers,
        )
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertIn("results", data)

    # -------------------------------------------------------------------------
    # Agent endpoints
    # -------------------------------------------------------------------------
    def test_agent_dashboard_endpoint_authenticated(self):
        status, body = self._get(
            f"{self.live_server_url}/agents/api/dashboard/",
            headers=self.auth_headers,
        )
        # 200 or 403 (if user is not an agent)
        self.assertIn(status, [200, 403])

    def test_agent_detail_endpoint(self):
        # First get an agent ID from the list
        status, body = self._get(f"{self.live_server_url}/agents/api/agents/")
        self.assertEqual(status, 200)
        data = json.loads(body)
        results = data.get("results", [])
        if results:
            agent_id = results[0]["id"]
            status2, body2 = self._get(
                f"{self.live_server_url}/agents/api/agents/{agent_id}/"
            )
            self.assertEqual(status2, 200)
        else:
            self.skipTest("No agents available to test detail endpoint")

    # -------------------------------------------------------------------------
    # Property detail endpoint
    # -------------------------------------------------------------------------
    def test_property_detail_endpoint(self):
        # First get a property ID from the list
        status, body = self._get(f"{self.live_server_url}/properties/api/properties/")
        self.assertEqual(status, 200)
        data = json.loads(body)
        results = data.get("results", [])
        if results:
            property_id = results[0]["id"]
            status2, body2 = self._get(
                f"{self.live_server_url}/properties/api/properties/{property_id}/"
            )
            self.assertEqual(status2, 200)
        else:
            self.skipTest("No properties available to test detail endpoint")
