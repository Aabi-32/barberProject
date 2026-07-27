from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('Auth', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='barberprofile',
            name='slot_duration_minutes',
            field=models.PositiveIntegerField(default=30),
        ),
    ]
