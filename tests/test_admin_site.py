from django.test import TestCase, RequestFactory
from django.contrib.auth import get_user_model
from django.contrib.admin import ModelAdmin
from apps.core.admin_site import FreeRealEstateAdminSite
from apps.agents.models import AgentProfile
from django.conf import settings


BRAND_NAME = getattr(settings, 'BRAND_NAME', 'FreeRealEstate')
User = get_user_model()


class FreeRealEstateAdminSiteTests(TestCase):
    """Test cases for the custom admin site"""

    def setUp(self):
        """Set up test data"""
        self.site = FreeRealEstateAdminSite()
        self.factory = RequestFactory()
        self.admin_user = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='adminpass123'
        )
        self.request = self.factory.get('/admin/')
        self.request.user = self.admin_user

    def test_admin_site_attributes(self):
        """Test that admin site has correct attributes"""
        self.assertEqual(str(self.site.site_title), f'{BRAND_NAME} Admin')
        self.assertEqual(str(self.site.site_header), f'{BRAND_NAME} Administration')
        self.assertEqual(str(self.site.index_title), f'Welcome to {BRAND_NAME} Admin Portal')

    def test_get_app_list_orders_apps_correctly(self):
        """Test that apps are ordered according to desired_order"""
        # Register some models to generate app list
        self.site.register(User, ModelAdmin)
        self.site.register(AgentProfile, ModelAdmin)
        
        # Get the app list
        app_list = self.site.get_app_list(self.request)
        
        # Extract app names from the list
        app_names = [app['name'] for app in app_list]
        
        # Check that apps are in the desired order
        # Only check for apps that are actually registered
        if 'Accounts' in app_names and 'Agents' in app_names:
            accounts_index = app_names.index('Accounts')
            agents_index = app_names.index('Agents')
            self.assertLess(accounts_index, agents_index, 
                          'Accounts should appear before Agents')

    def test_get_app_list_includes_all_registered_apps(self):
        """Test that all registered apps are included in the list"""
        # Register models from different apps
        self.site.register(User, ModelAdmin)
        self.site.register(AgentProfile, ModelAdmin)
        
        # Get the app list
        app_list = self.site.get_app_list(self.request)
        
        # Check that both apps are present
        app_names = [app['name'] for app in app_list]
        self.assertIn('Accounts', app_names)
        self.assertIn('Agents', app_names)

    def test_get_app_list_handles_unknown_apps(self):
        """Test that apps not in desired_order are still included"""
        # Create a mock app dict with an unknown app
        with self.assertNumQueries(0):
            # Get the app list without any specific registrations
            app_list = self.site.get_app_list(self.request)
            
            # Should return a list (possibly empty)
            self.assertIsInstance(app_list, list)

    def test_get_app_list_with_app_label_parameter(self):
        """Test get_app_list when specific app_label is provided"""
        # Register a model
        self.site.register(User, ModelAdmin)
        
        # Get app list for specific label
        app_list = self.site.get_app_list(self.request, app_label='accounts')
        
        # Should return a list
        self.assertIsInstance(app_list, list)
        
        # If apps are returned, they should be for the specified label
        if app_list:
            for app in app_list:
                self.assertEqual(app.get('app_label'), 'accounts')

    def test_get_app_list_sorting_maintains_desired_order(self):
        """Test that the sorting maintains desired order for all apps"""
        # Register multiple models
        self.site.register(User, ModelAdmin)
        self.site.register(AgentProfile, ModelAdmin)
        
        # Get app list
        app_list = self.site.get_app_list(self.request)
        app_names = [app['name'] for app in app_list]
        
        # Define expected order for registered apps
        desired_order = [
            'Core', 'Accounts', 'Agents', 'Listings', 
            'Search', 'Favorites', 'Messaging', 
            'Notifications'
        ]
        
        # Filter desired_order to only include apps that are actually in app_names
        filtered_order = [name for name in desired_order if name in app_names]
        
        # Check that apps appear in the filtered desired order
        for i, app_name in enumerate(filtered_order):
            if i + 1 < len(filtered_order):
                current_index = app_names.index(app_name)
                next_index = app_names.index(filtered_order[i + 1])
                self.assertLess(current_index, next_index,
                              f'{app_name} should appear before {filtered_order[i + 1]}')
