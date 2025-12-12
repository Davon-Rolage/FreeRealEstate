import factory
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import datetime, timedelta
import random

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
    years_of_experience = factory.Faker("random_int", min=0, max=20)
    specialties = factory.Faker("sentence", nb_words=3)
    languages = factory.Faker("sentence", nb_words=2)
    service_areas = factory.LazyFunction(lambda: ["Bangkok", "Phuket"])
    commission_rate = factory.Faker("random_int", min=1, max=10)
    is_verified_agent = False
    verification_documents = []
    average_rating = factory.Faker("random_int", min=1, max=5)
    total_sales = factory.Faker("random_int", min=0, max=100)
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
    years_of_experience = factory.Faker("random_int", min=1, max=30)
    specialties = factory.Faker("sentence", nb_words=3)
    languages = factory.Faker("sentence", nb_words=2)
    service_areas = factory.LazyFunction(lambda: ["Bangkok", "Phuket", "Chiang Mai"])
    commission_rate = factory.Faker("random_int", min=1, max=10)
    is_verified_agent = True
    verification_documents = []
    average_rating = factory.Faker("random_int", min=1, max=5)
    total_sales = factory.Faker("random_int", min=0, max=100)
