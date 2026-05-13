from django.contrib import admin
from apps.core.admin_site import admin_site

# Import all admin classes
from apps.listings.admin import PropertyTypeAdmin, AvailabilityAdmin, ListingAdmin, ListingImageAdmin, PropertyFeatureAdmin
from apps.accounts.admin import UserAdmin, ProfileAdmin
from apps.agents.admin import AgencyAdmin, AgentProfileAdmin
from apps.search.admin import SavedSearchAdmin, SearchHistoryAdmin
from apps.favorites.admin import FavoriteAdmin
from apps.messaging.admin import ThreadAdmin, MessageAdmin
from apps.notifications.admin import NotificationAdmin, EmailNotificationAdmin

# Import all models
from apps.listings.models import PropertyType, Availability, Listing, ListingImage, PropertyFeature
from apps.accounts.models import User, Profile
from apps.agents.models import Agency, AgentProfile
from apps.search.models import SavedSearch, SearchHistory
from apps.favorites.models import Favorite
from apps.messaging.models import Thread, Message
from apps.notifications.models import Notification, EmailNotification

# Register all models with the custom admin site
admin_site.register(PropertyType, PropertyTypeAdmin)
admin_site.register(Availability, AvailabilityAdmin)
admin_site.register(Listing, ListingAdmin)
admin_site.register(ListingImage, ListingImageAdmin)
admin_site.register(PropertyFeature, PropertyFeatureAdmin)

admin_site.register(User, UserAdmin)
admin_site.register(Profile, ProfileAdmin)

admin_site.register(Agency, AgencyAdmin)
admin_site.register(AgentProfile, AgentProfileAdmin)

admin_site.register(SavedSearch, SavedSearchAdmin)
admin_site.register(SearchHistory, SearchHistoryAdmin)

admin_site.register(Favorite, FavoriteAdmin)

admin_site.register(Thread, ThreadAdmin)
admin_site.register(Message, MessageAdmin)

admin_site.register(Notification, NotificationAdmin)
admin_site.register(EmailNotification, EmailNotificationAdmin)

