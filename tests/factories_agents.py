import factory
from django.contrib.auth import get_user_model
from tests.factories import UserFactory, AgentUserFactory

User = get_user_model()


class AgencyFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "agents.Agency"
        skip_postgeneration_save = True
    
    name = factory.Faker("company")
    description = factory.Faker("text", max_nb_chars=500)
    address = factory.Faker("address")
    phone = factory.Faker("phone_number")
    email = factory.LazyAttribute(lambda obj: f"contact@{obj.name.lower().replace(' ', '')}.com")
    website = factory.LazyAttribute(lambda obj: f"https://{obj.name.lower().replace(' ', '')}.com")
    license_number = factory.Faker("bothify", text="AGENCY####")
    established_year = factory.Faker("random_int", min=1950, max=2023)
    is_active = True
    
    @factory.post_generation
    def logo(self, create, extracted, **kwargs):
        # Skip image generation in tests unless explicitly provided
        pass


class AgentProfileFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "agents.AgentProfile"
    
    user = factory.SubFactory(AgentUserFactory)
    agency = factory.SubFactory(AgencyFactory)
    license_number = factory.Faker("bothify", text="??????####")
    bio = factory.Faker("text", max_nb_chars=500)
    phone = factory.Faker("phone_number")
    is_verified = True
    verification_documents = []
    years_of_experience = factory.Faker("random_int", min=1, max=30)
    specialties = factory.LazyAttribute(lambda obj: "Residential, Commercial")
    languages = factory.LazyAttribute(lambda obj: "English, Spanish")
    service_areas = factory.LazyAttribute(lambda obj: ["New York", "Los Angeles"])
    average_rating = factory.Faker("random_int", min=1, max=5)
    total_sales = factory.Faker("random_int", min=0, max=100)
    commission_rate = factory.Faker("random_int", min=1, max=10)
    social_links = {}
