from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models


class Notification(models.Model):
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=30, blank=False)
    body = models.CharField(max_length=250, blank=False)

    # Generic relation so a notification can point at any model (e.g. an Appointment
    # or a Review). object_id is a CharField rather than an int because Appointments
    # uses a UUID primary key.
    related_object_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, null=True, blank=True)
    related_object_id = models.CharField(max_length=255, null=True, blank=True)
    related_object = GenericForeignKey('related_object_type', 'related_object_id')

    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} to {self.recipient}"




