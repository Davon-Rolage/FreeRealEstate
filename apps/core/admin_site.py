from django.contrib.admin import AdminSite
from django.utils.translation import gettext_lazy
from django.conf import settings

BRAND_NAME = getattr(settings, 'BRAND_NAME', 'FreeRealEstate')


class FreeRealEstateAdminSite(AdminSite):
    site_title = gettext_lazy(f'{BRAND_NAME} Admin')
    site_header = gettext_lazy(f'{BRAND_NAME} Administration')
    index_title = gettext_lazy(f'Welcome to {BRAND_NAME} Admin Portal')

    def get_app_list(self, request, app_label=None):
        """
        Return a sorted list of all installed apps that have been
        registered in this site.
        """
        app_dict = self._build_app_dict(request, app_label)
        
        # Sort the apps alphabetically by their verbose_name
        app_list = sorted(app_dict.values(), key=lambda x: x['name'].lower())
        
        # Define the desired order of apps
        desired_order = [
            'Core', 'Accounts', 'Agents', 'Listings', 
            'Search', 'Favorites', 'Messaging', 
            'Notifications',
        ]
        
        # Reorder the apps according to desired_order
        ordered_app_list = []
        for app_name in desired_order:
            for app in app_list:
                if app['name'] == app_name:
                    ordered_app_list.append(app)
                    break
        
        # Add any apps not in the desired order
        for app in app_list:
            if app not in ordered_app_list:
                ordered_app_list.append(app)
        
        return ordered_app_list


# Create a custom admin site instance
admin_site = FreeRealEstateAdminSite(name='freerealestate_admin')
