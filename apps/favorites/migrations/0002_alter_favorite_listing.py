# Generated manually to update FK reference after listing models moved to listings app.

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('favorites', '0001_initial'),
        ('listings', '0001_initial'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AlterField(
                    model_name='favorite',
                    name='listing',
                    field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='listings.listing'),
                ),
            ],
            database_operations=[],
        ),
    ]
