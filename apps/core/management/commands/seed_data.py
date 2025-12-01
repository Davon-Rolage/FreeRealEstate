from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from decimal import Decimal
import random
import os
import requests
from io import BytesIO
from django.core.files.base import ContentFile
from faker import Faker

from apps.core.models import PropertyType, Availability, Listing, PropertyFeature, Image
from apps.agents.models import Agency, AgentProfile
from apps.accounts.models import UserProfile

User = get_user_model()
fake = Faker()

class Command(BaseCommand):
    help = 'Seed the database with sample data for testing'

    def handle(self, *args, **options):
        self.stdout.write('Starting to seed database...')
        
        # Create property types
        self.create_property_types()
        
        # Create availabilities
        self.create_availabilities()
        
        # Create users
        self.create_users()
        
        # Create agencies and agents
        self.create_agencies_and_agents()
        
        # Create listings with images
        self.create_listings_with_images()
        
        self.stdout.write(self.style.SUCCESS('Database seeded successfully!'))

    def create_property_types(self):
        if PropertyType.objects.exists():
            self.stdout.write('Property types already exist. Skipping.')
            return
            
        self.stdout.write('Creating property types...')
        property_types = [
            {'name': 'House', 'icon': '🏠'},
            {'name': 'Apartment', 'icon': '🏢'},
            {'name': 'Condo', 'icon': '🏘️'},
            {'name': 'Townhouse', 'icon': '🏡'},
            {'name': 'Villa', 'icon': '🏰'},
            {'name': 'Studio', 'icon': '🏠'},
            {'name': 'Loft', 'icon': '🏢'},
            {'name': 'Penthouse', 'icon': '🏰'},
        ]
        
        for prop_type in property_types:
            PropertyType.objects.get_or_create(
                name=prop_type['name'],
                defaults={'icon': prop_type['icon']}
            )
        
        self.stdout.write(f'Created {len(property_types)} property types')

    def create_availabilities(self):
        if Availability.objects.exists():
            self.stdout.write('Availabilities already exist. Skipping.')
            return
            
        self.stdout.write('Creating availabilities...')
        availabilities = [
            {'name': 'For Sale', 'color': '#FF6B6B'},
            {'name': 'For Rent', 'color': '#4ECDC4'},
            {'name': 'For Sale/Rent', 'color': '#45B7D1'},
            {'name': 'Pending', 'color': '#FFA07A'},
            {'name': 'Sold', 'color': '#98D8C8'},
            {'name': 'Rented', 'color': '#6C5CE7'},
            {'name': 'Off Market', 'color': '#95A5A6'},
            {'name': 'Under Contract', 'color': '#FFD93D'},
            {'name': 'Coming Soon', 'color': '#6BCF7F'},
            {'name': 'Price Reduced', 'color': '#FF6B9D'},
        ]
        
        for availability in availabilities:
            Availability.objects.get_or_create(
                name=availability['name'],
                defaults={'color': availability['color']}
            )
        
        self.stdout.write(f'Created {len(availabilities)} availabilities')

    def create_users(self):
        self.stdout.write('Creating users...')
        
        # Create admin user
        admin_user, created = User.objects.get_or_create(
            email='admin@admin.com',
            username='admin',
            defaults={
                'first_name': 'Admin',
                'last_name': 'User',
                'is_staff': True,
                'is_superuser': True,
                'is_agent': False,
                'is_verified': True,
            }
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
            UserProfile.objects.create(user=admin_user)
        
        # Create regular users
        for i in range(30):
            email = f'user{i+1}@example.com'
            username = f'user{i+1}'
            user, created = User.objects.get_or_create(
                email=email,
                username=username,
                defaults={
                    'first_name': fake.first_name(),
                    'last_name': fake.last_name(),
                    'is_agent': False,
                    'is_verified': random.choice([True, False]),
                    'phone_number': fake.phone_number(),
                    'bio': fake.text(max_nb_chars=200),
                    'location': fake.city(),
                }
            )
            if created:
                user.set_password('password123')
                user.save()
                UserProfile.objects.create(
                    user=user,
                    preferred_language=random.choice(['en', 'es', 'fr']),
                    email_notifications=random.choice([True, False]),
                    push_notifications=random.choice([True, False]),
                )
        
        self.stdout.write('Created 31 users (1 admin + 30 regular users)')

    def create_agencies_and_agents(self):
        # Check if agencies already exist
        if Agency.objects.exists():
            self.stdout.write('Agencies already exist. Skipping agency and agent creation.')
            return
            
        self.stdout.write('Creating agencies and agents...')
        
        # Create agencies
        agencies_data = [
            {
                'name': 'Premium Real Estate',
                'description': 'Luxury properties and exceptional service',
                'website': 'https://premiumrealestate.com',
                'phone': '+1-555-0101',
                'email': 'info@premiumrealestate.com',
                'address': '123 Main St, New York, NY 10001, USA',
            },
            {
                'name': 'Coastal Properties',
                'description': 'Beachfront and coastal real estate specialists',
                'website': 'https://coastalproperties.com',
                'phone': '+1-555-0102',
                'email': 'info@coastalproperties.com',
                'address': '456 Ocean Ave, Miami Beach, FL 33139, USA',
            },
            {
                'name': 'Urban Living Realty',
                'description': 'City apartments and urban homes',
                'website': 'https://urbanliving.com',
                'phone': '+1-555-0103',
                'email': 'info@urbanliving.com',
                'address': '789 City Center, Chicago, IL 60601, USA',
            },
            {
                'name': 'Suburban Dreams Realty',
                'description': 'Family homes in suburban neighborhoods',
                'website': 'https://suburbandreams.com',
                'phone': '+1-555-0104',
                'email': 'info@suburbandreams.com',
                'address': '321 Maple Drive, Austin, TX 73301, USA',
            },
            {
                'name': 'Mountain View Properties',
                'description': 'Scenic mountain and rural properties',
                'website': 'https://mountainview.com',
                'phone': '+1-555-0105',
                'email': 'info@mountainview.com',
                'address': '555 Pine Ridge, Denver, CO 80202, USA',
            },
        ]
        
        for agency_data in agencies_data:
            agency, created = Agency.objects.get_or_create(
                name=agency_data['name'],
                defaults=agency_data
            )
        
        # Create agent users and profiles
        for i in range(15):
            email = f'agent{i+1}@example.com'
            username = f'agent{i+1}'
            user, created = User.objects.get_or_create(
                email=email,
                username=username,
                defaults={
                    'first_name': fake.first_name(),
                    'last_name': fake.last_name(),
                    'is_agent': True,
                    'is_verified': True,
                    'phone_number': fake.phone_number(),
                    'bio': fake.text(max_nb_chars=200),
                    'location': fake.city(),
                }
            )
            if created:
                user.set_password('password123')
                user.save()
                UserProfile.objects.create(user=user)
                
                # Create agent profile
                agency = Agency.objects.order_by('?').first()
                AgentProfile.objects.create(
                    user=user,
                    agency=agency,
                    license_number=f'RL{random.randint(100000, 999999)}',
                    specialties=random.choice([
                        'Residential', 'Commercial', 'Luxury', 
                        'Investment', 'Property Management', 'First-Time Buyers'
                    ]),
                    years_of_experience=random.randint(1, 25),
                    average_rating=round(random.uniform(3.5, 5.0), 1),
                    phone=fake.phone_number(),
                    bio=fake.text(max_nb_chars=300),
                    languages=random.sample(['English', 'Spanish', 'French', 'Mandarin', 'German'], k=random.randint(1, 3)),
                    is_verified=True,
                )
        
        self.stdout.write('Created 5 agencies and 15 agents')

    def download_placeholder_image(self, width, height, category='property'):
        """Download a placeholder image from Lorem Picsum"""
        try:
            # Use Lorem Picsum for realistic property images
            url = f'https://picsum.photos/{width}/{height}?random={random.randint(1, 1000)}'
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                return ContentFile(response.content, f'property_{random.randint(1000, 9999)}.jpg')
        except Exception as e:
            self.stdout.write(f'Failed to download image: {e}')
            return None

    def create_listings_with_images(self):
        # Check if listings already exist
        if Listing.objects.exists():
            self.stdout.write('Listings already exist. Skipping listing creation.')
            return
            
        self.stdout.write('Creating 100 listings with images...')
        
        property_types = list(PropertyType.objects.all())
        availabilities = list(Availability.objects.all())
        agents = list(AgentProfile.objects.all())
        
        cities_data = [
            {'city': 'New York', 'state': 'NY', 'price_multiplier': 2.0},
            {'city': 'Los Angeles', 'state': 'CA', 'price_multiplier': 1.8},
            {'city': 'Chicago', 'state': 'IL', 'price_multiplier': 1.3},
            {'city': 'Houston', 'state': 'TX', 'price_multiplier': 1.0},
            {'city': 'Phoenix', 'state': 'AZ', 'price_multiplier': 1.1},
            {'city': 'Philadelphia', 'state': 'PA', 'price_multiplier': 1.2},
            {'city': 'San Antonio', 'state': 'TX', 'price_multiplier': 0.9},
            {'city': 'San Diego', 'state': 'CA', 'price_multiplier': 1.7},
            {'city': 'Dallas', 'state': 'TX', 'price_multiplier': 1.1},
            {'city': 'San Jose', 'state': 'CA', 'price_multiplier': 2.1},
            {'city': 'Austin', 'state': 'TX', 'price_multiplier': 1.2},
            {'city': 'Jacksonville', 'state': 'FL', 'price_multiplier': 0.8},
            {'city': 'Fort Worth', 'state': 'TX', 'price_multiplier': 0.9},
            {'city': 'Columbus', 'state': 'OH', 'price_multiplier': 1.0},
            {'city': 'Charlotte', 'state': 'NC', 'price_multiplier': 1.0},
            {'city': 'San Francisco', 'state': 'CA', 'price_multiplier': 2.5},
            {'city': 'Indianapolis', 'state': 'IN', 'price_multiplier': 0.9},
            {'city': 'Seattle', 'state': 'WA', 'price_multiplier': 1.9},
            {'city': 'Denver', 'state': 'CO', 'price_multiplier': 1.4},
            {'city': 'Boston', 'state': 'MA', 'price_multiplier': 1.8},
        ]
        
        features = [
            {'feature': 'Air Conditioning', 'icon': '❄️'},
            {'feature': 'Heating', 'icon': '🔥'},
            {'feature': 'Parking', 'icon': '🚗'},
            {'feature': 'Pool', 'icon': '🏊'},
            {'feature': 'Gym', 'icon': '💪'},
            {'feature': 'Garden', 'icon': '🌻'},
            {'feature': 'Balcony', 'icon': '🌅'},
            {'feature': 'Storage', 'icon': '📦'},
            {'feature': 'Security', 'icon': '🔒'},
            {'feature': 'Elevator', 'icon': '🛗'},
            {'feature': 'Pet Friendly', 'icon': '🐕'},
            {'feature': 'Furnished', 'icon': '🛋️'},
            {'feature': 'WiFi', 'icon': '📶'},
            {'feature': 'Smart Home', 'icon': '🏠'},
            {'feature': 'Solar Panels', 'icon': '☀️'},
            {'feature': 'Fireplace', 'icon': '🔥'},
            {'feature': 'Dishwasher', 'icon': '🍽️'},
            {'feature': 'Laundry', 'icon': '🧺'},
            {'feature': 'Walk-in Closet', 'icon': '🚪'},
            {'feature': 'Hardwood Floors', 'icon': '🪵'},
        ]
        
        listing_titles = [
            "Modern Downtown Apartment",
            "Spacious Family Home",
            "Luxury Penthouse Suite",
            "Cozy Studio Loft",
            "Beachfront Villa",
            "Mountain Retreat Cabin",
            "Historic Townhouse",
            "Contemporary Condo",
            "Suburban Dream House",
            "Urban Chic Loft",
            "Waterfront Property",
            "Garden Paradise Home",
            "Smart Tech Apartment",
            "Elegant Estate",
            "Minimalist Modern Home",
            "Victorian Charm House",
            "Art Deco Apartment",
            "Colonial Style Home",
            "Mediterranean Villa",
            "Industrial Loft Space",
        ]
        
        for i in range(100):
            city_data = random.choice(cities_data)
            agent = random.choice(agents)
            property_type = random.choice(property_types)
            availability = random.choice(availabilities)
            
            # Generate realistic pricing based on city and property type
            base_price = random.randint(150000, 1500000)
            if city_data['price_multiplier']:
                base_price = int(base_price * city_data['price_multiplier'])
            if property_type.name in ['Villa', 'Penthouse']:
                base_price = int(base_price * 1.8)
            elif property_type.name in ['Studio', 'Apartment']:
                base_price = int(base_price * 0.8)
            
            # Create listing
            listing, created = Listing.objects.get_or_create(
                title=f"{random.choice(listing_titles)} #{i+1}",
                defaults={
                    'slug': f'{fake.slug()}-{i}',
                    'description': fake.text(max_nb_chars=1500),
                    'sale_price': Decimal(base_price + random.randint(-100000, 200000)),
                    'rental_price': Decimal(random.randint(1200, 10000)) if random.choice([True, False]) else None,
                    'property_type': property_type,
                    'availability': availability,
                    'bedrooms': random.randint(0, 7),
                    'bathrooms': random.randint(1, 5),
                    'square_meters': Decimal(random.randint(40, 600)),
                    'address': fake.street_address(),
                    'city': city_data['city'],
                    'state': city_data['state'],
                    'postal_code': fake.zipcode(),
                    'country': 'USA',
                    'latitude': Decimal(str(random.uniform(25.0, 48.0))),
                    'longitude': Decimal(str(random.uniform(-125.0, -70.0))),
                    'is_public': True,
                    'is_featured': random.choice([True, False]) if i < 20 else False,  # First 20 are featured
                    'is_active': True,
                    'year_built': random.randint(1980, 2023),
                    'parking_spaces': random.randint(0, 4),
                    'garage': random.choice([True, False]),
                    'pool': random.choice([True, False]),
                    'garden': random.choice([True, False]),
                    'furnished': random.choice([True, False]),
                    'pet_friendly': random.choice([True, False]),
                    'listed_date': timezone.now() - timezone.timedelta(days=random.randint(1, 365)),
                    'view_count': random.randint(0, 2000),
                    'contact_count': random.randint(0, 100),
                    'user': agent.user,
                }
            )
            
            if created:
                # Add random features to the listing
                selected_features = random.sample(features, k=random.randint(4, 10))
                for feature_data in selected_features:
                    PropertyFeature.objects.create(
                        listing=listing,
                        feature=feature_data['feature'],
                        icon=feature_data['icon']
                    )
                
                # Add 2-5 images to each listing
                num_images = random.randint(2, 5)
                for img_index in range(num_images):
                    image_file = self.download_placeholder_image(800, 600)
                    if image_file:
                        Image.objects.create(
                            listing=listing,
                            image_file=image_file,
                            caption=f"{listing.title} - Image {img_index + 1}",
                            is_primary=(img_index == 0),  # First image is primary
                            order=img_index
                        )
                
                # Add to availabilities many-to-many
                additional_availabilities = random.sample(availabilities, k=random.randint(0, 2))
                listing.availabilities.add(*additional_availabilities)
                
                self.stdout.write(f'Created listing {i+1}/100: {listing.title}')
        
        self.stdout.write('Created 100 listings with features and images')
