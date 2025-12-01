from django.contrib import admin
from apps.core.admin_site import admin_site

# Import all admin classes
from apps.core.admin import PropertyTypeAdmin, AvailabilityAdmin, ListingAdmin, ImageAdmin, PropertyFeatureAdmin
from apps.accounts.admin import UserAdmin, UserProfileAdmin
from apps.agents.admin import AgencyAdmin, AgentProfileAdmin
from apps.search.admin import SavedSearchAdmin, SearchHistoryAdmin
from apps.favorites.admin import FavoriteAdmin
from apps.messaging.admin import ThreadAdmin, MessageAdmin, MessageAttachmentAdmin
from apps.notifications.admin import NotificationAdmin, EmailNotificationAdmin
from apps.reviews.admin import PropertyReviewAdmin, AgentReviewAdmin

# Import all models
from apps.core.models import PropertyType, Availability, Listing, Image, PropertyFeature
from apps.accounts.models import User, UserProfile
from apps.agents.models import Agency, AgentProfile
from apps.search.models import SavedSearch, SearchHistory
from apps.favorites.models import Favorite
from apps.messaging.models import Thread, Message, MessageAttachment
from apps.notifications.models import Notification, EmailNotification
from apps.reviews.models import PropertyReview, AgentReview

# Register all models with the custom admin site
admin_site.register(PropertyType, PropertyTypeAdmin)
admin_site.register(Availability, AvailabilityAdmin)
admin_site.register(Listing, ListingAdmin)
admin_site.register(Image, ImageAdmin)
admin_site.register(PropertyFeature, PropertyFeatureAdmin)

admin_site.register(User, UserAdmin)
admin_site.register(UserProfile, UserProfileAdmin)

admin_site.register(Agency, AgencyAdmin)
admin_site.register(AgentProfile, AgentProfileAdmin)

admin_site.register(SavedSearch, SavedSearchAdmin)
admin_site.register(SearchHistory, SearchHistoryAdmin)

admin_site.register(Favorite, FavoriteAdmin)

admin_site.register(Thread, ThreadAdmin)
admin_site.register(Message, MessageAdmin)
admin_site.register(MessageAttachment, MessageAttachmentAdmin)

admin_site.register(Notification, NotificationAdmin)
admin_site.register(EmailNotification, EmailNotificationAdmin)

admin_site.register(PropertyReview, PropertyReviewAdmin)
admin_site.register(AgentReview, AgentReviewAdmin)
