import json

import factory
from django.contrib.auth import get_user_model
from django.db import models
from django.utils import timezone

User = get_user_model()


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User
    
    email = factory.Sequence(lambda n: f"user{n}@example.com")
    username = factory.LazyAttribute(lambda obj: obj.email)
    first_name = factory.Faker("first_name")
    last_name = factory.Faker("last_name")
    is_active = True
    is_staff = False
    is_agent = False
    is_verified = False
    
    @factory.post_generation
    def password(self, create, extracted, **kwargs):
        if not create:
            return
        if extracted:
            self.set_password(extracted)
        else:
            self.set_password("testpass123")


class AgentUserFactory(UserFactory):
    is_agent = True
    is_verified = True
    
    class Meta:
        model = User


class SuperUserFactory(UserFactory):
    is_superuser = True
    is_staff = True
    is_agent = True
    is_verified = True

    class Meta:
        model = User


class ProfileFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "accounts.Profile"
    
    user = factory.SubFactory(UserFactory)
    bio = factory.Faker("text", max_nb_chars=500)
    phone = factory.Faker("phone_number")
    location = factory.Faker("city")
    website = factory.Faker("url")
    social_links = {}
    license_number = factory.Faker("bothify", text="???###")
    agency = None
    specialties = factory.Faker("sentence", nb_words=3)
    languages = factory.Faker("sentence", nb_words=2)
    service_areas = factory.LazyFunction(lambda: ["Bangkok", "Phuket"])
    commission_rate = factory.Faker("random_int", min=1, max=10)
    is_verified_agent = False
    verification_documents = []
    preferred_language = "en"
    email_notifications = True
    push_notifications = True
    message_popup_notifications = True
    saved_searches = []
    
    @factory.post_generation
    def profile_picture(self, create, extracted, **kwargs):
        # Skip image generation in tests unless explicitly provided
        pass
    
    @factory.post_generation
    def agency(self, create, extracted, **kwargs):
        if not create:
            return
        if extracted:
            self.agency = extracted
        elif self.user.is_agent:
            # Create a default agency for agents
            from tests.factories_agents import AgencyFactory
            self.agency = AgencyFactory()
            self.save()


class AgentProfileFactory(ProfileFactory):
    user = factory.SubFactory(AgentUserFactory)
    license_number = factory.Faker("bothify", text="??????####")
    specialties = factory.Faker("sentence", nb_words=3)
    languages = factory.Faker("sentence", nb_words=2)
    service_areas = factory.LazyFunction(lambda: ["Bangkok", "Phuket", "Chiang Mai"])
    commission_rate = factory.Faker("random_int", min=1, max=10)
    is_verified_agent = True
    verification_documents = []


class PropertyTypeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "core.PropertyType"
    
    name = factory.Faker("word")
    icon = factory.Faker("word")


class AmenityFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "core.PropertyFeature"
    
    listing = factory.SubFactory("tests.factories.ListingFactory")
    feature = factory.Faker("word")
    icon = factory.Faker("word")
    order = factory.Sequence(lambda n: n)


class ListingFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "core.Listing"

    title = factory.Faker("sentence", nb_words=4)
    description = factory.Faker("text", max_nb_chars=500)
    sale_price = factory.Faker("random_int", min=50000, max=1000000)
    rent_price = factory.Faker("random_int", min=500, max=5000)
    square_meters = factory.Faker("random_int", min=50, max=500)
    bedrooms = factory.Faker("random_int", min=1, max=5)
    bathrooms = factory.Faker("random_int", min=1, max=3)
    address = factory.Faker("address")
    city = factory.Faker("city")
    state = factory.Faker("state")
    country = factory.Faker("country")
    postal_code = factory.Faker("postalcode")
    user = factory.SubFactory(UserFactory)
    property_type = factory.SubFactory(PropertyTypeFactory)
    is_active = True
    is_featured = False
    is_public = True
    view_count = 0
    minimum_lease_months = factory.Faker("random_int", min=6, max=24)

    @factory.post_generation
    def amenities(self, create, extracted, **kwargs):
        if not create:
            return
        if extracted:
            for amenity in extracted:
                self.amenities.add(amenity)


class ListingImageFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "core.ListingImage"
    
    listing = factory.SubFactory(ListingFactory)
    image_file = factory.django.ImageField()
    order = None  # Will be set by _create method
    is_primary = False
    caption = factory.Faker("sentence", nb_words=3)
    
    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        # Auto-increment order for images within the same listing
        listing = kwargs.get('listing')
        if listing and kwargs.get('order') is None:
            # Get the highest order for this listing and add 1
            max_order = listing.images.aggregate(models.Max('order'))['order__max'] or 0
            kwargs['order'] = max_order + 1
        return super()._create(model_class, *args, **kwargs)
    
    @factory.post_generation
    def set_primary(self, create, extracted, **kwargs):
        if extracted:
            self.is_primary = True
            self.save()


class SavedSearchFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "search.SavedSearch"
    
    user = factory.SubFactory(UserFactory)
    name = factory.Faker("sentence", nb_words=3)
    search_params = factory.LazyAttribute(
    lambda _: {
        "city": "New York",
        "min_price": 100000,
        "max_price": 500000,
        "bedrooms": 2,
        "bathrooms": 2
    }
)
    email_alerts = factory.Faker("boolean")


class SearchHistoryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "search.SearchHistory"
    
    user = factory.SubFactory(UserFactory)
    search_params = factory.LazyFunction(
        lambda: json.dumps({
            "query": factory.Faker("sentence", nb_words=3).generate(),
            "city": factory.Faker("city").generate(),
        })
    )
    ip_address = factory.Faker("ipv4")


class NotificationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "notifications.Notification"
    
    user = factory.SubFactory(UserFactory)
    title = factory.Faker("sentence", nb_words=4)
    message = factory.Faker("text", max_nb_chars=200)
    notification_type = factory.Iterator([
        "info", "success", "warning", "error", 
        "message", "property_update", "agent_request"
    ])
    is_read = False
    read_at = None
    action_url = factory.Faker("url")
    created_at = factory.LazyFunction(timezone.now)
    expires_at = None
    
    @factory.post_generation
    def mark_as_read(self, create, extracted, **kwargs):
        if extracted:
            self.is_read = True
            self.read_at = timezone.now()
            self.save()


# class NotificationPreferenceFactory(factory.django.DjangoModelFactory):
#     class Meta:
#         model = "notifications.NotificationPreference"
#     
#     user = factory.SubFactory(UserFactory)
#     email_notifications = True
#     push_notifications = True
#     message_notifications = True
#     property_update_notifications = True
#     agent_request_notifications = True


# class PushDeviceFactory(factory.django.DjangoModelFactory):
#     class Meta:
#         model = "notifications.PushDevice"
#     
#     user = factory.SubFactory(UserFactory)
#     device_id = factory.Faker("uuid4")
#     device_type = factory.Iterator(["android", "ios", "web"])
#     registration_token = factory.Faker("uuid4")
#     is_active = True
#     created_at = factory.LazyFunction(timezone.now)
