from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Reviews(models.Model):
    # One review per appointment; customer/barber are derived from it below so
    # they can never drift from who the appointment was actually with.
    appointment = models.OneToOneField('appointments.Appointments', on_delete=models.CASCADE, related_name='review' , null=True , blank=True)
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], null=True , blank=True)
    comments = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True , blank=True)

    class Meta:
        ordering = ['-created_at']

    @property
    def customer(self):
        return self.appointment.customer

    @property
    def barber(self):
        return self.appointment.barber

    def __str__(self):
        return f"{self.rating}★ review for {self.barber} by {self.customer}"
