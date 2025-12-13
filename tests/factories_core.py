import factory
import io
from PIL import Image
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.utils import timezone
from decimal import Decimal
from tests.factories import UserFactory, AgentUserFactory

User = get_user_model()


class PropertyTypeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "core.PropertyType"
    
    name = factory.Iterator(["House", "Apartment", "Condo", "Villa", "Townhouse"])
    icon = factory.Faker("word")
    description = factory.Faker("text", max_nb_chars=200)


class AvailabilityFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "core.Availability"

    code = factory.Iterator(["for_sale", "for_rent", "sold", "rented"])
    name = factory.Iterator(["For Sale", "For Rent", "Sold", "Rented"])
    color = factory.Iterator(["#007bff", "#28a745", "#dc3545", "#ffc107"])


class ListingFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "core.Listing"
    
    title = factory.Faker("sentence", nb_words=6)
    description = factory.Faker("text", max_nb_chars=1000)
    sale_price = factory.Faker("random_int", min=100000, max=1000000)
    rental_price = factory.Faker("random_int", min=500, max=5000)
    property_type = factory.SubFactory(PropertyTypeFactory)
    availability = factory.SubFactory(AvailabilityFactory)
    bedrooms = factory.Faker("random_int", min=1, max=6)
    bathrooms = factory.Faker("random_int", min=1, max=4)
    square_meters = factory.Faker("random_int", min=50, max=500)
    address = factory.Faker("address")
    city = factory.Faker("city")
    state = factory.Faker("state")
    postal_code = factory.Faker("postalcode")
    country = "Thailand"
    latitude = factory.Faker("latitude")
    longitude = factory.Faker("longitude")
    is_public = True
    is_featured = False
    is_active = True
    year_built = factory.Faker("random_int", min=1980, max=2023)
    parking_spaces = factory.Faker("random_int", min=0, max=3)
    garage = factory.Faker("boolean")
    pool = factory.Faker("boolean")
    garden = factory.Faker("boolean")
    furnished = factory.Faker("boolean")
    pet_friendly = factory.Faker("boolean")
    listed_date = factory.LazyFunction(timezone.now)
    view_count = factory.Faker("random_int", min=0, max=1000)
    contact_count = factory.Faker("random_int", min=0, max=50)
    user = factory.SubFactory(UserFactory)
    
    @factory.post_generation
    def images(self, create, extracted, **kwargs):
        if not create:
            return
        
        if extracted:
            for image in extracted:
                self.images.add(image)
        else:
            # Create some default images
            ListingImageFactory.create_batch(3, listing=self)
    
    @factory.post_generation
    def propertyfeature_set(self, create, extracted, **kwargs):
        if not create:
            return
        
        if extracted:
            for feature in extracted:
                self.propertyfeature_set.add(feature)
        else:
            # Create some default features
            PropertyFeatureFactory.create_batch(2, listing=self)


class ListingImageFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "core.ListingImage"
    
    listing = factory.SubFactory(ListingFactory)
    caption = factory.Faker("sentence", nb_words=4)
    is_primary = False
    order = factory.Sequence(lambda n: n)
    
    @factory.post_generation
    def image_file(self, create, extracted, **kwargs):
        if not create:
            return
        
        # Generate a simple test image
        image = Image.new('RGB', (100, 100), 'blue')
        image_io = io.BytesIO()
        image.save(image_io, format='JPEG')
        image_io.seek(0)
        
        # Create a unique filename
        filename = f"test_image_{self.id or 'new'}.jpg"
        
        # Save the image
        self.image_file.save(filename, ContentFile(image_io.getvalue()), save=True)


class PropertyFeatureFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "core.PropertyFeature"
    
    listing = factory.SubFactory(ListingFactory)
    feature = factory.Iterator([
        "Air Conditioning", "Heating", "Laundry", "Dishwasher",
        "Storage", "Balcony", "Elevator", "Security System"
    ])
    icon = factory.Faker("word")
    created_at = factory.LazyFunction(timezone.now)
