# Generated manually to move listing models from core to listings app
# without dropping existing database tables (db_table is preserved).

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0001_initial'),
        ('favorites', '0001_initial'),
        ('notifications', '0001_initial'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.DeleteModel('PropertyFeature'),
                migrations.DeleteModel('ListingImage'),
                migrations.DeleteModel('Listing'),
                migrations.DeleteModel('Availability'),
                migrations.DeleteModel('PropertyType'),
            ],
            database_operations=[],
        ),
    ]
