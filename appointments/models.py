import uuid

from django.conf import settings
from django.db import models

ACTIVE_APPOINTMENT_STATUSES = ('pending', 'confirmed')


class WorkingHours(models.Model):

    DAY_CHOICES = (
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
        (6, 'Sunday'),
    )

    barber = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='working_hours')
    day_of_week = models.PositiveSmallIntegerField(choices=DAY_CHOICES)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_day_off = models.BooleanField(default=False)

    class Meta:
        unique_together = ('barber', 'day_of_week')
        ordering = ['day_of_week', 'start_time']

    def __str__(self):
        return f"{self.barber} - {self.get_day_of_week_display()}"


class Timeslots(models.Model):
    barber = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='timeslots')
    working_hours = models.ForeignKey(
        WorkingHours, on_delete=models.SET_NULL, null=True, blank=True, related_name='generated_timeslots'
    )
    date=models.DateField()
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    is_booked = models.BooleanField(default=False)

    class Meta:
        unique_together = ('barber', 'start_datetime')
        ordering = ['start_datetime']

    def __str__(self):
        return f"{self.barber} @ {self.start_datetime}"


class Appointments(models.Model):

    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('no_show', 'No Show'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    barber = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='barber_appointments')
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='customer_appointments')
    timeslot = models.ForeignKey(Timeslots, on_delete=models.PROTECT, related_name='appointments')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['timeslot'],
                condition=models.Q(status__in=ACTIVE_APPOINTMENT_STATUSES),
                name='one_active_appointment_per_timeslot',
            ),
        ]

    def __str__(self):
        return f"{self.customer} with {self.barber} @ {self.timeslot.start_datetime}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        is_booked = self.status in ACTIVE_APPOINTMENT_STATUSES
        if self.timeslot.is_booked != is_booked:
            self.timeslot.is_booked = is_booked
            self.timeslot.save(update_fields=['is_booked'])
