# Generated manually to move listing models from core to listings app
# without recreating existing database tables (db_table is preserved).

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.CreateModel(
                    name='Availability',
                    fields=[
                        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                        ('name', models.CharField(max_length=50, unique=True)),
                        ('code', models.CharField(max_length=50, unique=True)),
                        ('color', models.CharField(default='#007bff', max_length=7)),
                    ],
                    options={
                        'verbose_name': 'Availability',
                        'verbose_name_plural': 'Availabilities',
                        'db_table': 'core_availability',
                    },
                ),
                migrations.CreateModel(
                    name='PropertyType',
                    fields=[
                        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                        ('name', models.CharField(max_length=50, unique=True)),
                        ('icon', models.CharField(blank=True, max_length=50)),
                        ('description', models.TextField(blank=True)),
                    ],
                    options={
                        'verbose_name': 'Property Type',
                        'verbose_name_plural': 'Property Types',
                        'db_table': 'core_propertytype',
                    },
                ),
                migrations.CreateModel(
                    name='Listing',
                    fields=[
                        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                        ('title', models.CharField(max_length=255)),
                        ('slug', models.SlugField(blank=True, unique=True)),
                        ('description', models.TextField(blank=True, null=True)),
                        ('sale_price', models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True)),
                        ('rent_price', models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True)),
                        ('minimum_lease_months', models.PositiveIntegerField(blank=True, help_text='Minimum lease months for rental properties', null=True)),
                        ('address', models.CharField(blank=True, max_length=255, null=True)),
                        ('city', models.CharField(blank=True, max_length=100, null=True)),
                        ('state', models.CharField(blank=True, max_length=100, null=True)),
                        ('postal_code', models.CharField(blank=True, max_length=20, null=True)),
                        ('country', models.CharField(blank=True, default='Thailand', max_length=100, null=True)),
                        ('latitude', models.DecimalField(blank=True, decimal_places=6, max_digits=9, null=True)),
                        ('longitude', models.DecimalField(blank=True, decimal_places=6, max_digits=9, null=True)),
                        ('is_public', models.BooleanField(default=False)),
                        ('is_featured', models.BooleanField(default=False)),
                        ('is_active', models.BooleanField(default=True)),
                        ('square_meters', models.DecimalField(blank=True, decimal_places=2, max_digits=8, null=True)),
                        ('bedrooms', models.PositiveIntegerField(blank=True, null=True)),
                        ('bathrooms', models.PositiveIntegerField(blank=True, null=True)),
                        ('furnished', models.BooleanField(default=False)),
                        ('pet_friendly', models.BooleanField(default=False)),
                        ('listed_date', models.DateTimeField(default=django.utils.timezone.now)),
                        ('view_count', models.PositiveIntegerField(default=0)),
                        ('contact_count', models.PositiveIntegerField(default=0)),
                        ('search_text', models.TextField(blank=True, help_text='Full-text search index field', null=True)),
                        ('created_at', models.DateTimeField(auto_now_add=True)),
                        ('updated_at', models.DateTimeField(auto_now=True)),
                        ('availability', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='listings_primary', to='listings.availability')),
                        ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='listings', to=settings.AUTH_USER_MODEL)),
                        ('property_type', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to='listings.propertytype')),
                    ],
                    options={
                        'verbose_name': 'Listing',
                        'verbose_name_plural': 'Listings',
                        'ordering': ['-created_at'],
                        'db_table': 'core_listing',
                    },
                ),
                migrations.CreateModel(
                    name='ListingImage',
                    fields=[
                        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                        ('image_file', models.ImageField(upload_to='listing_images/')),
                        ('caption', models.CharField(blank=True, max_length=255)),
                        ('is_primary', models.BooleanField(default=False)),
                        ('order', models.PositiveIntegerField(default=0)),
                        ('processing_status', models.CharField(choices=[('pending', 'Pending'), ('complete', 'Complete'), ('error', 'Error')], default='pending', max_length=20)),
                        ('uploaded_at', models.DateTimeField(auto_now_add=True)),
                        ('listing', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='images', to='listings.listing')),
                    ],
                    options={
                        'verbose_name': 'Listing Image',
                        'verbose_name_plural': 'Listing Images',
                        'ordering': ['order'],
                        'db_table': 'core_listingimage',
                    },
                ),
                migrations.CreateModel(
                    name='PropertyFeature',
                    fields=[
                        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                        ('feature', models.CharField(max_length=100)),
                        ('icon', models.CharField(blank=True, max_length=50)),
                        ('order', models.PositiveIntegerField(default=0)),
                        ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                        ('listing', models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name='propertyfeature_set', to='listings.listing')),
                    ],
                    options={
                        'verbose_name': 'Property Feature',
                        'verbose_name_plural': 'Property Features',
                        'ordering': ['order', 'created_at'],
                        'db_table': 'core_propertyfeature',
                    },
                ),
                migrations.AddIndex(
                    model_name='listing',
                    index=models.Index(fields=['city'], name='core_listin_city_978b37_idx'),
                ),
                migrations.AddIndex(
                    model_name='listing',
                    index=models.Index(fields=['property_type'], name='core_listin_propert_ce00bc_idx'),
                ),
                migrations.AddIndex(
                    model_name='listing',
                    index=models.Index(fields=['is_public', 'is_active'], name='core_listin_is_publ_13d028_idx'),
                ),
                migrations.AddIndex(
                    model_name='listing',
                    index=models.Index(fields=['-created_at'], name='core_listin_created_82491e_idx'),
                ),
                migrations.AddIndex(
                    model_name='listing',
                    index=models.Index(fields=['sale_price'], name='core_listin_sale_pr_18c157_idx'),
                ),
                migrations.AddIndex(
                    model_name='listing',
                    index=models.Index(fields=['rent_price'], name='core_listin_rent_pr_ff8b7e_idx'),
                ),
                migrations.AddIndex(
                    model_name='listing',
                    index=models.Index(fields=['is_public', 'is_active', '-created_at'], name='listing_public_active_created'),
                ),
                migrations.AddIndex(
                    model_name='listing',
                    index=models.Index(fields=['city', 'property_type'], name='listing_city_type'),
                ),
            ],
            database_operations=[],
        ),
    ]
