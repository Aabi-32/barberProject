import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('appointments', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='workinghours',
            name='barber',
            field=models.ForeignKey(default=None, on_delete=django.db.models.deletion.CASCADE, related_name='working_hours', to=settings.AUTH_USER_MODEL),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='workinghours',
            name='day_of_week',
            field=models.PositiveSmallIntegerField(choices=[(0, 'Monday'), (1, 'Tuesday'), (2, 'Wednesday'), (3, 'Thursday'), (4, 'Friday'), (5, 'Saturday'), (6, 'Sunday')], default=0),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='workinghours',
            name='start_time',
            field=models.TimeField(default='09:00:00'),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='workinghours',
            name='end_time',
            field=models.TimeField(default='17:00:00'),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='workinghours',
            name='is_day_off',
            field=models.BooleanField(default=False),
        ),
        migrations.AlterUniqueTogether(
            name='workinghours',
            unique_together={('barber', 'day_of_week')},
        ),
        migrations.AlterModelOptions(
            name='workinghours',
            options={'ordering': ['day_of_week', 'start_time']},
        ),
        migrations.AddField(
            model_name='timeslots',
            name='barber',
            field=models.ForeignKey(default=None, on_delete=django.db.models.deletion.CASCADE, related_name='timeslots', to=settings.AUTH_USER_MODEL),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='timeslots',
            name='working_hours',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='generated_timeslots', to='appointments.workinghours'),
        ),
        migrations.AddField(
            model_name='timeslots',
            name='date',
            field=models.DateField(default='2026-01-01'),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='timeslots',
            name='start_datetime',
            field=models.DateTimeField(default='2026-01-01T00:00:00Z'),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='timeslots',
            name='end_datetime',
            field=models.DateTimeField(default='2026-01-01T00:00:00Z'),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='timeslots',
            name='is_booked',
            field=models.BooleanField(default=False),
        ),
        migrations.AlterUniqueTogether(
            name='timeslots',
            unique_together={('barber', 'start_datetime')},
        ),
        migrations.AlterModelOptions(
            name='timeslots',
            options={'ordering': ['start_datetime']},
        ),
        migrations.AlterField(
            model_name='appointments',
            name='id',
            field=models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False),
        ),
        migrations.AddField(
            model_name='appointments',
            name='barber',
            field=models.ForeignKey(default=None, on_delete=django.db.models.deletion.CASCADE, related_name='barber_appointments', to=settings.AUTH_USER_MODEL),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='appointments',
            name='customer',
            field=models.ForeignKey(default=None, on_delete=django.db.models.deletion.CASCADE, related_name='customer_appointments', to=settings.AUTH_USER_MODEL),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='appointments',
            name='timeslot',
            field=models.ForeignKey(default=None, on_delete=django.db.models.deletion.PROTECT, related_name='appointments', to='appointments.timeslots'),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='appointments',
            name='status',
            field=models.CharField(choices=[('pending', 'Pending'), ('confirmed', 'Confirmed'), ('completed', 'Completed'), ('cancelled', 'Cancelled'), ('no_show', 'No Show')], db_index=True, default='pending', max_length=20),
        ),
        migrations.AddField(
            model_name='appointments',
            name='created_at',
            field=models.DateTimeField(auto_now_add=True, default='2026-01-01T00:00:00Z'),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='appointments',
            name='updated_at',
            field=models.DateTimeField(auto_now=True),
        ),
        migrations.AlterModelOptions(
            name='appointments',
            options={'ordering': ['-created_at']},
        ),
        migrations.AddConstraint(
            model_name='appointments',
            constraint=models.UniqueConstraint(condition=models.Q(('status__in', ('pending', 'confirmed'))), fields=('timeslot',), name='one_active_appointment_per_timeslot'),
        ),
    ]
