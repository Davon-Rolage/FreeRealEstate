import factory
from django.contrib.auth import get_user_model
from tests.factories import UserFactory
from tests.factories_core import ListingFactory

User = get_user_model()


class FavoriteFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "favorites.Favorite"
    
    user = factory.SubFactory(UserFactory)
    listing = factory.SubFactory(ListingFactory)
    notes = factory.Faker("text", max_nb_chars=500)
    price_changed = False
    alert_settings = {}


class NotificationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "notifications.Notification"
    
    user = factory.SubFactory(UserFactory)
    notification_type = factory.Iterator([
        'message', 'favorite', 'review', 'listing', 
        'system', 'info', 'warning', 'error', 'success'
    ])
    title = factory.Faker("sentence", nb_words=4)
    message = factory.Faker("text", max_nb_chars=500)
    is_read = False
    sender = factory.SubFactory(UserFactory)
    listing = factory.SubFactory(ListingFactory)
    action_url = factory.Faker("url")


class EmailNotificationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "notifications.EmailNotification"
    
    user = factory.SubFactory(UserFactory)
    subject = factory.Faker("sentence", nb_words=4)
    body = factory.Faker("text", max_nb_chars=1000)
    is_sent = False




class SavedSearchFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "search.SavedSearch"
    
    user = factory.SubFactory(UserFactory)
    name = factory.Faker("sentence", nb_words=3)
    search_params = factory.LazyFunction(lambda: {
        'city': 'Bangkok',
        'property_type': 'Apartment',
        'min_price': 100000,
        'max_price': 500000
    })
    email_alerts = factory.Faker("boolean")


class SearchHistoryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "search.SearchHistory"
    
    user = factory.SubFactory(UserFactory)
    search_params = factory.LazyFunction(lambda: {
        'query': 'house in bangkok',
        'filters': {'property_type': 'House'}
    })
    ip_address = factory.Faker("ipv4")
