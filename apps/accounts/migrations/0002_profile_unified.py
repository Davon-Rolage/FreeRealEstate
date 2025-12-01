# Generated migration for unified Profile model

from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings


class Migration(migrations.Migration):

    dependencies = [
        ('agents', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('accounts', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Profile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('profile_picture', models.ImageField(blank=True, upload_to='profile_pics/')),
                ('bio', models.TextField(blank=True, max_length=500)),
                ('phone', models.CharField(blank=True, max_length=20)),
                ('location', models.CharField(blank=True, max_length=100)),
                ('website', models.URLField(blank=True)),
                ('social_links', models.JSONField(blank=True, default=dict)),
                ('license_number', models.CharField(blank=True, help_text='Required for agents', max_length=50)),
                ('years_of_experience', models.PositiveIntegerField(default=0, help_text='Years of professional experience')),
                ('specialties', models.CharField(blank=True, help_text='Comma-separated specialties', max_length=255)),
                ('languages', models.CharField(blank=True, help_text='Comma-separated languages', max_length=255)),
                ('service_areas', models.JSONField(blank=True, default=list, help_text='List of service areas/regions')),
                ('commission_rate', models.DecimalField(blank=True, decimal_places=2, help_text='Commission rate percentage', max_digits=5, null=True)),
                ('is_verified_agent', models.BooleanField(default=False, help_text='Whether this agent is verified')),
                ('verification_documents', models.JSONField(blank=True, default=list, help_text='Uploaded verification documents')),
                ('average_rating', models.DecimalField(decimal_places=2, default=0, help_text='Average rating from reviews', max_digits=3)),
                ('total_sales', models.PositiveIntegerField(default=0, help_text='Total number of sales completed')),
                ('preferred_language', models.CharField(default='en', help_text='Preferred interface language', max_length=10)),
                ('email_notifications', models.BooleanField(default=True, help_text='Receive email notifications')),
                ('push_notifications', models.BooleanField(default=True, help_text='Receive push notifications')),
                ('saved_searches', models.JSONField(blank=True, default=list, help_text='Saved property searches')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('agency', models.ForeignKey(blank=True, help_text='Optional for agents', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='agents', to='agents.agency')),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='profile', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Profile',
                'verbose_name_plural': 'Profiles',
            },
        ),
        migrations.RenameModel(
            old_name='UserProfile',
            new_name='UserProfile_Legacy',
        ),
    ]
