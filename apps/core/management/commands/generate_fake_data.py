import os
import sys
import random
import requests
import io
from decimal import Decimal
from datetime import datetime, timedelta
from PIL import Image

from faker import Faker
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils.text import slugify
from django.utils import timezone
from django.core.management.base import BaseCommand

from apps.accounts.models import Profile
from apps.agents.models import Agency, AgentProfile
from apps.core.models import PropertyType, Availability, Listing, ListingImage, PropertyFeature
from apps.favorites.models import Favorite
from apps.messaging.models import Thread, Message
from apps.notifications.models import Notification, EmailNotification

User = get_user_model()
fake = Faker()

# Configuration
NUM_USERS = 20 # 50
NUM_AGENTS = 10 # 15
NUM_AGENCIES = 3 # 8
NUM_LISTINGS = 50 # 100
NUM_FAVORITES = 50 # 200
NUM_THREADS = 20 # 60
NUM_MESSAGES = 50 # 300
NUM_NOTIFICATIONS = 30 # 150

# Sample data
PROPERTY_TYPES = [
    'Apartment', 'House', 'Condo', 'Townhouse', 'Villa', 
    'Studio', 'Penthouse', 'Loft', 'Cottage', 'Mansion', 'Other'
]

# Realistic listing titles by property type
LISTING_TITLES = {
    'Apartment': [
        'Modern Downtown Apartment with City Views',
        'Cozy Studio in Heart of City',
        'Luxury Apartment with Amenities',
        'Spacious 2BR Apartment Near Transit',
        'Penthouse Apartment with Rooftop Access',
        'Renovated Apartment in Historic Building',
        'Affordable Apartment for First-Time Buyers',
        'Pet-Friendly Apartment with Park Views'
    ],
    'House': [
        'Beautiful Family Home in Quiet Neighborhood',
        'Charming Colonial with Modern Updates',
        'Spacious Ranch Home with Large Yard',
        'Modern Contemporary House',
        'Victorian Home with Original Character',
        'New Construction Home with Warranty',
        'Waterfront House with Private Dock',
        'Suburban Family Home with Great Schools'
    ],
    'Condo': [
        'Luxury Condo in Prime Location',
        'Beachfront Condo with Ocean Views',
        'Golf Course Condo with Premium Views',
        'Urban Condo with Modern Design',
        'Resort-Style Condo with Pool Access',
        'High-Rise Condo with City Skyline Views',
        'Garden-Level Condo with Private Patio',
        'Corner Condo with Extra Windows'
    ],
    'Townhouse': [
        'Modern Townhouse in Gated Community',
        'End Unit Townhouse with Extra Space',
        'Multi-Level Townhouse with Garage',
        'Contemporary Townhouse Near Shopping',
        'Traditional Townhouse with Modern Kitchen',
        'Luxury Townhouse with Premium Finishes',
        'Family Townhouse with Backyard',
        'Townhouse with Rooftop Terrace'
    ],
    'Villa': [
        'Mediterranean Villa with Ocean Views',
        'Luxury Villa with Private Pool',
        'Modern Villa with Glass Walls',
        'Secluded Villa in Prestigious Area',
        'Estate Villa with Extensive Grounds',
        'Contemporary Villa with Smart Home',
        'Beach Villa with Direct Beach Access',
        'Mountain Villa with Scenic Views'
    ],
    'Studio': [
        'Efficient Studio in Prime Location',
        'Cozy Studio with Great Natural Light',
        'Modern Studio with Open Layout',
        'Affordable Studio for Students',
        'Luxury Studio with City Views',
        'Renovated Studio with New Appliances',
        'Studio with Separate Sleeping Area',
        'Downtown Studio with Walk Score 95'
    ],
    'Penthouse': [
        'Exclusive Penthouse with 360° Views',
        'Luxury Penthouse with Private Elevator',
        'Rooftop Penthouse with Terrace',
        'Modern Penthouse with High Ceilings',
        'Penthouse Suite with Premium Finishes',
        'Top Floor Penthouse with City Views',
        'Spacious Penthouse with Entertainment Space',
        'Designer Penthouse in Luxury Building'
    ],
    'Loft': [
        'Industrial Loft with Exposed Brick',
        'Modern Loft with Open Concept',
        'Artist Loft with Natural Light',
        'Converted Warehouse Loft',
        'Luxury Loft with Downtown Views',
        'Spacious Loft with High Ceilings',
        'Contemporary Loft in Trendy Neighborhood',
        'Hardwood Loft with Modern Kitchen'
    ],
    'Cottage': [
        'Charming Cottage with Garden',
        'Cozy Cottage in Wooded Setting',
        'Beach Cottage with Ocean Access',
        'Country Cottage with Modern Updates',
        'Storybook Cottage with Character',
        'Renovated Cottage with New Systems',
        'Lakeside Cottage with Private Dock',
        'Mountain Cottage with Scenic Views'
    ],
    'Mansion': [
        'Grand Estate with manicured Grounds',
        'Luxury Mansion with Pool Complex',
        'Historic Mansion with Modern Amenities',
        'Modern Mansion with Smart Home Technology',
        'Estate Mansion with Guest House',
        'Waterfront Mansion with Private Beach',
        'Contemporary Mansion with Infinity Pool',
        'Mansion with Entertainment Wing'
    ]
}

# Default titles for any property type
DEFAULT_LISTING_TITLES = [
    'Stunning Property in Prime Location',
    'Beautiful Home with Modern Features',
    'Perfect Property for Your Family',
    'Move-In Ready Home with Updates',
    ' renovated Property with Great Value',
    'Charming Property with Character',
    'Modern Property with Premium Finishes',
    'Spacious Property with Great Layout'
]

AVAILABILITY_TYPES = [
    ('for_sale', 'For Sale', '#28a745'),
    ('for_rent', 'For Rent', '#007bff'),
    ('for_sale_and_rent', 'For Sale/Rent', '#007bff'),
    ('sold', 'Sold', '#6c757d'),
    ('rented', 'Rented', '#ffc107'),
    ('under_contract', 'Under Contract', '#fd7e14'),
    ('coming_soon', 'Coming Soon', '#6f42c1'),
    ('other', 'Other', '#fd7e14'),
]

SPECIALTIES = [
    'Luxury Properties', 'First-Time Buyers', 'Commercial Real Estate',
    'Investment Properties', 'Vacation Homes', 'New Construction',
    'Relocation Services', 'Property Management', 'Foreclosure Properties',
    'Short Sales', 'Multi-Family Homes', 'Waterfront Properties'
]

LANGUAGES = [
    'English', 'Spanish', 'French', 'German', 'Mandarin', 
    'Japanese', 'Korean', 'Arabic', 'Portuguese', 'Russian',
    'Thai', 'Vietnamese', 'Malay', 'Indonesian', 'Hindi'
]

# Thailand locations
THAILAND_CITIES = [
    'Bangkok', 'Chiang Mai', 'Phuket', 'Pattaya', 'Krabi',
    'Hua Hin', 'Koh Samui', 'Chiang Rai', 'Ayutthaya', 'Phang Nga',
    'Khon Kaen', 'Surat Thani', 'Nonthaburi', 'Pak Kret', 'Hat Yai',
    'Udon Thani', 'Nakhon Ratchasima', 'Chonburi', 'Rayong', 'Phitsanulok'
]

THAILAND_PROVINCES = [
    'Bangkok', 'Samut Prakan', 'Nonthaburi', 'Pathum Thani', 'Phra Nakhon Si Ayutthaya',
    'Chonburi', 'Chachoengsao', 'Rayong', 'Chanthaburi', 'Trat',
    'Chiang Mai', 'Lamphun', 'Lampang', 'Phayao', 'Chiang Rai',
    'Mae Hong Son', 'Nan', 'Phrae', 'Uttaradit', 'Sukhothai',
    'Phitsanulok', 'Phichit', 'Kamphaeng Phet', 'Tak', 'Nakhon Sawan',
    'Uthai Thani', 'Lopburi', 'Sing Buri', 'Chainat', 'Nakhon Nayok',
    'Saraburi', 'Nakhon Pathom', 'Suphanburi', 'Kanchanaburi', 'Ratchaburi',
    'Phetchaburi', 'Prachuap Khiri Khan', 'Nakhon Si Thammarat', 'Krabi',
    'Phang Nga', 'Surat Thani', 'Phuket', 'Ranong', 'Chumphon',
    'Songkhla', 'Satun', 'Trang', 'Phatthalung', 'Pattani', 'Yala',
    'Narathiwat', 'Ubon Ratchathani', 'Sisaket', 'Yasothon', 'Chaiyaphum',
    'Amnat Charoen', 'Nong Khai', 'Loei', 'Udon Thani', 'Nong Bua Lamphu',
    'Sakon Nakhon', 'Nakhon Phanom', 'Mukdahan', 'Kalasin', 'Maha Sarakham',
    'Roi Et', 'Khon Kaen', 'Chaiyaphum', 'Nakhon Ratchasima', 'Buriram',
    'Surin'
]

# Additional Thai-specific listing titles
THAI_LISTING_TITLES = {
    'Condo': [
        'Luxury Sukhumvit Condo with BTS Access',
        'Riverside Condo with Chao Phraya Views',
        'Phuket Beachfront Condo with Ocean Views',
        'Chiang Mai Condo Near Night Bazaar',
        'Pattaya Condo with Sea Views',
        'Modern Asoke Condo with Facilities',
        'Thonglor Luxury Condo',
        'Sukhumvit Park View Condo',
        'Silom Business District Condo',
        'Phuket Patong Condo Near Beach'
    ],
    'House': [
        'Bangkok Villa with Private Pool',
        'Chiang Mai Traditional Thai House',
        'Phuket Pool Villa with Garden',
        'Hua Hin Beach House',
        'Pattaya Modern House',
        'Bangkok Townhouse in Prime Location',
        'Chiang Rai Mountain View House',
        'Koh Samui Beach House',
        'Krabi Pool Villa',
        'Ayutthaya Historic House'
    ],
    'Apartment': [
        'Sukhumvit Modern Apartment',
        'Chiang Mai City Center Apartment',
        'Phuket Patong Beach Apartment',
        'Bangkok Riverside Apartment',
        'Silom Business Apartment',
        'Asoke Luxury Apartment',
        'Thonglor Designer Apartment',
        'Chiang Mai Nimman Apartment',
        'Pattaya Sea View Apartment',
        'Bangkok Sathorn Apartment'
    ],
    'Villa': [
        'Phuket Luxury Pool Villa',
        'Koh Samui Beachfront Villa',
        'Krabi Sea View Villa',
        'Hua Hin Private Pool Villa',
        'Chiang Mai Mountain Villa',
        'Pattaya Luxury Villa',
        'Bangkok Suburban Villa',
        'Phang Nga Bay Villa',
        'Koh Phangan Beach Villa',
        'Koh Tao Hillside Villa'
    ],
    'Townhouse': [
        'Bangkok Modern Townhouse',
        'Chiang Mai City Townhouse',
        'Phuket Townhouse Near Beach',
        'Pattaya Townhouse with Garden',
        'Hua Hin Beach Townhouse',
        'Sukhumvit Townhouse',
        'Chiang Rai Townhouse',
        'Khon Kaen Modern Townhouse'
    ]
}

PROPERTY_FEATURES = [
    'Air Conditioning', 'Heating', 'Central Air', 'Hardwood Floors',
    'Carpet', 'Tile Floors', 'Granite Countertops', 'Stainless Steel Appliances',
    'Dishwasher', 'Washer/Dryer', 'Laundry Room', 'Storage Space',
    'Balcony', 'Patio', 'Deck', 'Fireplace', 'Walk-in Closet',
    'High Ceilings', 'Natural Light', 'Updated Kitchen', 'Modern Bathroom',
    'Smart Home', 'Security System', 'Gated Community', 'EV Charging'
]


class Command(BaseCommand):
    help = 'Generate fake data for the FreeRealEstate application'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before generating new data',
        )
        parser.add_argument(
            '--users',
            type=int,
            default=20,
            help='Number of users to create',
        )
        parser.add_argument(
            '--agents',
            type=int,
            default=10,
            help='Number of agents to create',
        )
        parser.add_argument(
            '--agencies',
            type=int,
            default=3,
            help='Number of agencies to create',
        )
        parser.add_argument(
            '--listings',
            type=int,
            default=20,
            help='Number of listings to create',
        )

    def handle(self, *args, **options):
        global NUM_USERS, NUM_AGENTS, NUM_AGENCIES, NUM_LISTINGS
        global NUM_FAVORITES, NUM_THREADS, NUM_MESSAGES, NUM_NOTIFICATIONS
        
        # Update global variables based on command arguments
        NUM_USERS = options['users']
        NUM_AGENTS = options['agents']
        NUM_AGENCIES = options['agencies']
        NUM_LISTINGS = options['listings']
        NUM_FAVORITES = NUM_LISTINGS * 2
        NUM_THREADS = NUM_USERS
        NUM_MESSAGES = NUM_THREADS * 2
        NUM_NOTIFICATIONS = NUM_USERS * 1
        
        self.stdout.write("Starting fake data generation...")
        self.stdout.write("=" * 50)
        
        # Clear existing data if requested
        if options['clear']:
            self.stdout.write("Clearing existing data...")
            EmailNotification.objects.all().delete()
            Notification.objects.all().delete()
            Message.objects.all().delete()
            Thread.objects.all().delete()
            Favorite.objects.all().delete()
            PropertyFeature.objects.all().delete()
            ListingImage.objects.all().delete()
            Listing.objects.all().delete()
            AgentProfile.objects.all().delete()
            Profile.objects.all().delete()
            Agency.objects.all().delete()
            Availability.objects.all().delete()
            PropertyType.objects.all().delete()
            User.objects.all().exclude(is_superuser=True).delete()
        
        # Create base data
        self.create_moderators_group()
        self.create_property_types()
        self.create_availabilities()
        agencies = self.create_agencies()
        users = self.create_users_and_profiles(NUM_USERS)
        agent_profiles = self.create_agent_profiles(users, agencies)
        listings = self.create_listings(users)
        
        # Create related data
        self.create_listing_images(listings)
        self.create_favorites(users, listings)
        threads = self.create_messages_and_threads(users)
        self.create_notifications(users, listings, agent_profiles)
        self.create_email_notifications(users)
        
        self.stdout.write("=" * 50)
        self.stdout.write(self.style.SUCCESS("Fake data generation completed!"))
        self.stdout.write(f"Created: {NUM_USERS} users, {NUM_AGENCIES} agencies, {NUM_LISTINGS} listings")
        self.stdout.write(f"Created: {NUM_FAVORITES} favorites, {NUM_THREADS} message threads")
        self.stdout.write(f"Created: {NUM_MESSAGES} messages, {NUM_NOTIFICATIONS} notifications")
        self.stdout.write("You can now login with any user email and password 'password123'")

    def create_moderators_group(self):
        """Create moderators group with necessary permissions"""
        self.stdout.write("Creating moderators group...")
        
        # Get or create the moderators group
        moderators_group, created = Group.objects.get_or_create(name='moderators')
        
        if created:
            # Add permissions for managing agent verification requests
            permissions = [
                'view_agentverificationrequest',
                'change_agentverificationrequest',
                'delete_agentverificationrequest',
                'add_agentverificationrequest',
                'view_verificationdocument',
                'change_verificationdocument',
                'delete_verificationdocument',
                'add_verificationdocument',
            ]
            
            for perm in permissions:
                try:
                    permission = Permission.objects.get(
                        codename=perm,
                        content_type__app_label='agents'
                    )
                    moderators_group.permissions.add(permission)
                    self.stdout.write(f"  ✓ Added permission: {perm}")
                except Permission.DoesNotExist:
                    self.stdout.write(f"  ✗ Permission not found: {perm}")
        
        # Assign superuser to moderators group
        superuser = User.objects.filter(is_superuser=True).first()
        if superuser:
            superuser.groups.add(moderators_group)
            self.stdout.write("  ✓ Added superuser to moderators group")
        
        return moderators_group

    def create_property_types(self):
        """Create property types"""
        self.stdout.write("Creating property types...")
        for prop_type in PROPERTY_TYPES:
            PropertyType.objects.get_or_create(
                name=prop_type,
                defaults={'icon': fake.random_element(['home', 'building', 'house', 'apartment'])}
            )

    def create_availabilities(self):
        """Create availability types"""
        self.stdout.write("Creating availability types...")
        for code, name, color in AVAILABILITY_TYPES:
            Availability.objects.get_or_create(
                name=name,
                defaults={'color': color},
                code=code,
            )

    def create_agencies(self):
        """Create fake agencies"""
        self.stdout.write(f"Creating {NUM_AGENCIES} agencies...")
        agencies = []
        for _ in range(NUM_AGENCIES):
            agency = Agency.objects.create(
                name=fake.company(),
                description=fake.paragraph(nb_sentences=3),
                address=fake.address(),
                phone=fake.numerify(text='###-###-####'),  # Format: 123-456-7890
                email=fake.company_email(),
                website=fake.url(),
                license_number=fake.bothify(text='???-#####'),
                established_year=fake.year(),
                is_active=True
            )
            agencies.append(agency)
        return agencies

    def create_users_and_profiles(self, num_users):
        """Create fake users and profiles"""

        users = []
        if not User.objects.filter(is_superuser=True).exists():
            self.stdout.write("Creating superuser...")
            users.append(User.objects.create_superuser(
                username='admin',
                email='admin@admin.com',
                password='admin'
            ))

        self.stdout.write(f"Creating {num_users} users and profiles...")
        for i in range(num_users):
            first_name = fake.first_name()
            last_name = fake.last_name()
            username = f"{first_name.lower()}{last_name.lower()}{random.randint(1, 999)}"
            email = fake.email()
            
            user = User.objects.create_user(
                username=username,
                email=email,
                password='password123',
                first_name=first_name,
                last_name=last_name,
                phone_number=fake.numerify(text='###-###-####'),  # Format: 123-456-7890
                is_agent=(i < NUM_AGENTS),  # First 15 users are agents
                is_verified=fake.boolean(chance_of_getting_true=70),
                date_of_birth=fake.date_of_birth(minimum_age=18, maximum_age=80)
            )
            
            profile = Profile.objects.create(
                user=user,
                bio=fake.paragraph(nb_sentences=2),
                phone=fake.numerify(text='###-###-####'),  # Format: 123-456-7890
                location=fake.city(),
                website=fake.url() if fake.boolean() else '',
                social_links={
                    'facebook': fake.url(),
                    'twitter': fake.url(),
                    'linkedin': fake.url()
                } if fake.boolean() else {},
                specialties=', '.join(random.sample(SPECIALTIES, random.randint(1, 4))) if user.is_agent else '',
                languages=', '.join(random.sample(LANGUAGES, random.randint(1, 3))) if user.is_agent else '',
                service_areas=fake.random_elements(elements=[fake.city() for _ in range(20)], unique=True, length=random.randint(3, 8)) if user.is_agent else [],
                commission_rate=Decimal(str(round(random.uniform(1.0, 10.0), 2))) if user.is_agent else None,
                is_verified_agent=fake.boolean(chance_of_getting_true=60) if user.is_agent else False,
                verification_documents=[f"doc_{i}.pdf" for i in range(random.randint(1, 3))] if user.is_agent else [],
                preferred_language=random.choice(['en', 'es', 'fr', 'de']),
                email_notifications=fake.boolean(chance_of_getting_true=80),
                push_notifications=fake.boolean(chance_of_getting_true=70),
                message_popup_notifications=fake.boolean(chance_of_getting_true=60),
                saved_searches=fake.random_elements(elements=[f"search_{i}" for i in range(10)], unique=True, length=random.randint(0, 5))
            )
            users.append(user)
        
        return users

    def create_agent_profiles(self, users, agencies):
        """Create agent profiles for agent users"""
        self.stdout.write("Creating agent profiles...")
        agent_users = [user for user in users if user.is_agent]
        agent_profiles = []
        
        for user in agent_users:
            agent_profile = AgentProfile.objects.create(
                user=user,
                agency=random.choice(agencies) if fake.boolean(chance_of_getting_true=80) else None,
                license_number=fake.bothify(text='???-#####'),
                bio=fake.paragraph(nb_sentences=3),
                phone=fake.numerify(text='###-###-####'),  # Format: 123-456-7890
                is_verified=fake.boolean(chance_of_getting_true=60),
                verification_documents=[f"doc_{i}.pdf" for i in range(random.randint(1, 3))],
                specialties=', '.join(random.sample(SPECIALTIES, random.randint(1, 4))),
                languages=', '.join(random.sample(LANGUAGES, random.randint(1, 3))),
                service_areas=fake.random_elements(elements=[fake.city() for _ in range(20)], unique=True, length=random.randint(3, 8)),
                commission_rate=Decimal(str(round(random.uniform(1.0, 10.0), 2))),
                social_links={
                    'facebook': fake.url(),
                    'twitter': fake.url(),
                    'linkedin': fake.url()
                } if fake.boolean() else {}
            )
            agent_profiles.append(agent_profile)
        
        return agent_profiles

    def download_real_image(self, property_type, listing_id):
        """Download a real property image from online source"""
        try:
            # Use Lorem Picsum with property type keywords for relevant images
            keywords = {
                'Apartment': 'apartment,modern',
                'House': 'house,luxury',
                'Condo': 'condo,beach',
                'Townhouse': 'townhouse,modern',
                'Villa': 'villa,luxury',
                'Studio': 'studio,modern',
                'Penthouse': 'penthouse,luxury',
                'Loft': 'loft,industrial',
                'Cottage': 'cottage,cozy',
                'Mansion': 'mansion,estate'
            }
            
            keyword = keywords.get(property_type, 'house,modern')
            width = random.randint(800, 1200)
            height = random.randint(600, 900)
            
            # Try multiple image sources in order of preference
            image_sources = [
                # Lorem Picsum (more reliable)
                f"https://picsum.photos/{width}/{height}?random={listing_id}",
                # Unsplash as backup
                f"https://source.unsplash.com/{width}x{height}/?{keyword}&sig={listing_id}",
                # Another Picsum endpoint as final fallback
                f"https://picsum.photos/seed/{property_type}{listing_id}/{width}/{height}.jpg"
            ]
            
            for i, image_url in enumerate(image_sources):
                try:
                    response = requests.get(image_url, timeout=10)
                    response.raise_for_status()
                    
                    # Convert to PIL Image and optimize
                    img = Image.open(io.BytesIO(response.content))
                    
                    # Convert to RGB if necessary
                    if img.mode != 'RGB':
                        img = img.convert('RGB')
                    
                    # Resize if too large
                    if img.width > 1200 or img.height > 1200:
                        img.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
                    
                    # Save to bytes
                    img_bytes = io.BytesIO()
                    img.save(img_bytes, format='JPEG', quality=85)
                    img_bytes.seek(0)
                    
                    self.stdout.write(f"  ✓ Downloaded image from source {i+1} for {property_type}")
                    return img_bytes
                    
                except Exception as e:
                    self.stdout.write(f"  ✗ Source {i+1} failed for {property_type}: {e}")
                    continue
            
            # If all sources fail, create a colored placeholder
            raise Exception("All image sources failed")
        
        except Exception as e:
            self.stdout.write(f"Warning: Could not download image for {property_type}: {e}")
            # Create a simple colored placeholder as fallback
            img = Image.new('RGB', (800, 600), color=f"#{random.randint(100, 255):02x}{random.randint(100, 255):02x}{random.randint(100, 255):02x}")
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='JPEG', quality=85)
            img_bytes.seek(0)
            return img_bytes

    def get_realistic_title(self, property_type):
        """Get a realistic title based on property type"""
        # 50% chance to use Thai-specific titles
        if fake.boolean(chance_of_getting_true=50):
            thai_titles = THAI_LISTING_TITLES.get(property_type, [])
            if thai_titles:
                return random.choice(thai_titles)
        
        # Otherwise use default titles
        titles = LISTING_TITLES.get(property_type, DEFAULT_LISTING_TITLES)
        return random.choice(titles)

    def create_listings(self, users):
        """Create fake listings"""
        self.stdout.write(f"Creating {NUM_LISTINGS} listings...")
        property_types = list(PropertyType.objects.all())
        availabilities = list(Availability.objects.all())
        agents = list(User.objects.filter(is_agent=True))
        listings = []
        for i in range(NUM_LISTINGS):
            is_for_sale = fake.boolean()
            is_for_rent = not is_for_sale or fake.boolean(chance_of_getting_true=30)
            property_type = random.choice(property_types)
            
            listing = Listing.objects.create(
                title=self.get_realistic_title(property_type.name),
                description=fake.paragraph(nb_sentences=4),
                sale_price=Decimal(str(round(random.uniform(50000, 2000000), 2))) if is_for_sale else None,
                rental_price=Decimal(str(round(random.uniform(500, 5000), 2))) if is_for_rent else None,
                minimum_lease_months=random.randint(1, 12) if is_for_rent else None,
                property_type=property_type,
                availability=random.choice(availabilities),
                bedrooms=random.randint(1, 6),
                bathrooms=random.randint(1, 5),
                square_meters=Decimal(str(round(random.uniform(50, 500), 2))),
                address=fake.street_address(),
                city=random.choice(THAILAND_CITIES),
                state=random.choice(THAILAND_PROVINCES),
                postal_code=fake.postcode(),
                country='Thailand',
                # Thailand coordinates (approximate bounds)
                latitude=Decimal(str(round(random.uniform(5.61, 20.46), 6))),  # Thailand lat bounds
                longitude=Decimal(str(round(random.uniform(97.34, 105.64), 6))),  # Thailand lng bounds,
                is_public=fake.boolean(chance_of_getting_true=80),
                is_featured=fake.boolean(chance_of_getting_true=20),
                is_active=fake.boolean(chance_of_getting_true=90),
                year_built=random.randint(1950, 2023),
                parking_spaces=random.randint(0, 4),
                garage=fake.boolean(chance_of_getting_true=40),
                pool=fake.boolean(chance_of_getting_true=30),
                garden=fake.boolean(chance_of_getting_true=35),
                furnished=fake.boolean(chance_of_getting_true=25),
                pet_friendly=fake.boolean(chance_of_getting_true=40),
                listed_date=timezone.make_aware(fake.date_time_between(start_date='-2y', end_date='now')),
                view_count=random.randint(0, 1000),
                contact_count=random.randint(0, 50),
                user=random.choice(agents)
            )
            
            # Add property features
            num_features = random.randint(3, 8)
            features = random.sample(PROPERTY_FEATURES, num_features)
            for feature in features:
                PropertyFeature.objects.create(
                    listing=listing,
                    feature=feature,
                    icon=fake.random_element(['check', 'star', 'home', 'tool'])
                )
            
            listings.append(listing)
        
        return listings

    def create_listing_images(self, listings):
        """Create real listing images"""
        self.stdout.write("Creating listing images...")
        for x, listing in enumerate(listings):
            num_images = random.randint(1, 5)
            self.stdout.write(f"********** # {x+1}/{len(listings)}. Starting creating {num_images} images for {listing.title} **********")
            for i in range(num_images):
                try:
                    # Download real image
                    image_bytes = self.download_real_image(listing.property_type.name, f"{listing.id}_{i}")
                    
                    # Create Django file from downloaded image
                    image_file = SimpleUploadedFile(
                        f"listing_image_{listing.id}_{i}.jpg", 
                        image_bytes.getvalue(), 
                        content_type="image/jpeg"
                    )
                    
                    ListingImage.objects.create(
                        listing=listing,
                        image_file=image_file,
                        caption=fake.sentence(nb_words=4),
                        is_primary=(i == 0),
                        order=i
                    )
                    self.stdout.write(f"  ✓ Downloaded image for listing: {listing.title[:30]}...")
                    
                except Exception as e:
                    self.stdout.write(f"  ✗ Failed to create image for listing {listing.id}: {e}")
                    # Create fallback image
                    image_file = SimpleUploadedFile(
                        f"fallback_image_{listing.id}_{i}.jpg", 
                        b"fallback_image_content", 
                        content_type="image/jpeg"
                    )
                    
                    ListingImage.objects.create(
                        listing=listing,
                        image_file=image_file,
                        caption=f"Image for {listing.title}",
                        is_primary=(i == 0),
                        order=i
                    )

    def create_favorites(self, users, listings):
        """Create fake favorites"""
        self.stdout.write(f"Creating {NUM_FAVORITES} favorites...")
        for _ in range(NUM_FAVORITES):
            user = random.choice(users)
            listing = random.choice(listings)
            
            # Avoid duplicates
            if not Favorite.objects.filter(user=user, listing=listing).exists():
                Favorite.objects.create(
                    user=user,
                    listing=listing,
                    notes=fake.sentence(nb_words=10) if fake.boolean() else '',
                    price_changed=fake.boolean(chance_of_getting_true=20),
                    alert_settings={
                        'price_drop': fake.boolean(),
                        'status_change': fake.boolean(),
                        'new_listing': fake.boolean()
                    } if fake.boolean() else {}
                )

    def create_messages_and_threads(self, users):
        """Create fake messages and threads"""
        self.stdout.write(f"Creating {NUM_THREADS} threads and {NUM_MESSAGES} messages...")
        threads = []
        
        for _ in range(NUM_THREADS):
            sender = random.choice(users)
            recipient = random.choice([u for u in users if u != sender])
            
            thread = Thread.objects.create(
                sender=sender,
                recipient=recipient,
                subject=fake.sentence(nb_words=5).rstrip('.') if fake.boolean() else '',
                is_active=True,
                is_pinned_by_sender=fake.boolean(chance_of_getting_true=20),
                is_pinned_by_recipient=fake.boolean(chance_of_getting_true=20)
            )
            threads.append(thread)
            
            # Create messages for this thread
            num_messages = random.randint(1, 10)
            for i in range(num_messages):
                message_sender = sender if i % 2 == 0 else recipient
                message = Message.objects.create(
                    thread=thread,
                    sender=message_sender,
                    content=fake.paragraph(nb_sentences=random.randint(1, 5)),
                    is_read=fake.boolean(chance_of_getting_true=60)
                )
                
                # Set read timestamp if read
                if message.is_read:
                    message.read_at = timezone.now() - timedelta(minutes=random.randint(1, 1440))
                    message.save()
        
        return threads

    def create_notifications(self, users, listings, agent_profiles):
        """Create fake notifications"""
        self.stdout.write(f"Creating {NUM_NOTIFICATIONS} notifications...")
        notification_types = ['message', 'favorite', 'listing', 'system', 'info', 'warning', 'success']
        
        for _ in range(NUM_NOTIFICATIONS):
            user = random.choice(users)
            notification_type = random.choice(notification_types)
            
            notification = Notification.objects.create(
                user=user,
                notification_type=notification_type,
                title=fake.sentence(nb_words=4).rstrip('.'),
                message=fake.paragraph(nb_sentences=2),
                is_read=fake.boolean(chance_of_getting_true=50),
                sender=random.choice(users) if fake.boolean() and notification_type in ['message'] else None,
                listing=random.choice(listings) if fake.boolean() and notification_type in ['favorite', 'listing'] else None,
                agent=random.choice(agent_profiles) if fake.boolean() and notification_type == 'review' else None,
                action_url=fake.url() if fake.boolean() else ''
            )
            
            # Set read timestamp if read
            if notification.is_read:
                notification.read_at = timezone.now() - timedelta(minutes=random.randint(1, 1440))
                notification.save()

    def create_email_notifications(self, users):
        """Create fake email notifications"""
        self.stdout.write("Creating email notifications...")
        for _ in range(random.randint(20, 50)):
            EmailNotification.objects.create(
                user=random.choice(users),
                subject=fake.sentence(nb_words=5).rstrip('.'),
                body=fake.paragraph(nb_sentences=4),
                is_sent=fake.boolean(chance_of_getting_true=80)
            )

if __name__ == '__main__':
    pass
