from django.db.models.signals import post_save
from django.dispatch import Signal, receiver


# ---------------------------------------------------------------------------

appointment_booked = Signal()     # kwargs: appointment
appointment_confirmed = Signal()  # kwargs: appointment
appointment_cancelled = Signal()  # kwargs: appointment
appointment_completed = Signal()  # kwargs: appointment
review_created = Signal()         # kwargs: review


# ---------------------------------------------------------------------------
# Bridge: model post_save → custom signals
# String senders avoid circular imports; Django resolves them lazily.
# ---------------------------------------------------------------------------

@receiver(post_save, sender='appointments.Appointments')
def _on_appointment_save(sender, instance, created, update_fields, **kwargs):
    if created:
        appointment_booked.send(sender=sender, appointment=instance)
        return
    # Only react to explicit status updates from the service layer.
    if update_fields and 'status' in update_fields:
        status = instance.status
        if status == 'confirmed':
            appointment_confirmed.send(sender=sender, appointment=instance)
        elif status == 'cancelled':
            appointment_cancelled.send(sender=sender, appointment=instance)
        elif status == 'completed':
            appointment_completed.send(sender=sender, appointment=instance)


@receiver(post_save, sender='reviews.Reviews')
def _on_review_save(sender, instance, created, **kwargs):
    if created:
        review_created.send(sender=sender, review=instance)




@receiver(appointment_booked)
def _notify_appointment_booked(sender, appointment, **kwargs):
    from .services import notificationService
    notificationService.send_push(
        user=appointment.barber,
        title="New Booking",
        body=f"{appointment.customer} booked a slot at {appointment.timeslot.start_datetime:%H:%M}.",
        related_object=appointment,
    )
    notificationService.send_push(
        user=appointment.customer,
        title="Booking Received",
        body=f"Your appointment with {appointment.barber} is pending confirmation.",
        related_object=appointment,
    )
    notificationService.send_email(
        user=appointment.customer,
        subject="Booking received",
        message=(
            f"Your appointment with {appointment.barber} on "
            f"{appointment.timeslot.start_datetime:%b %d at %H:%M} is pending confirmation."
        ),
    )


@receiver(appointment_confirmed)
def _notify_appointment_confirmed(sender, appointment, **kwargs):
    from .services import notificationService
    notificationService.send_push(
        user=appointment.customer,
        title="Appointment Confirmed",
        body=f"Your appointment on {appointment.timeslot.start_datetime:%b %d at %H:%M} is confirmed.",
        related_object=appointment,
    )
    notificationService.send_email(
        user=appointment.customer,
        subject="Appointment confirmed",
        message=(
            f"Your appointment with {appointment.barber} on "
            f"{appointment.timeslot.start_datetime:%b %d at %H:%M} is confirmed."
        ),
    )


@receiver(appointment_cancelled)
def _notify_appointment_cancelled(sender, appointment, **kwargs):
    from .services import notificationService
    notificationService.send_push(
        user=appointment.customer,
        title="Appointment Cancelled",
        body=f"Your appointment on {appointment.timeslot.start_datetime:%b %d at %H:%M} was cancelled.",
        related_object=appointment,
    )
    notificationService.send_push(
        user=appointment.barber,
        title="Appointment Cancelled",
        body=f"{appointment.customer}'s appointment on {appointment.timeslot.start_datetime:%b %d at %H:%M} was cancelled.",
        related_object=appointment,
    )
    notificationService.send_email(
        user=appointment.customer,
        subject="Appointment cancelled",
        message=(
            f"Your appointment with {appointment.barber} on "
            f"{appointment.timeslot.start_datetime:%b %d at %H:%M} was cancelled."
        ),
    )


@receiver(appointment_completed)
def _notify_appointment_completed(sender, appointment, **kwargs):
    from .services import notificationService
    notificationService.send_push(
        user=appointment.customer,
        title="Visit Complete",
        body=f"Thanks for visiting {appointment.barber}! Leave a review to share your experience.",
        related_object=appointment,
    )
    notificationService.send_email(
        user=appointment.customer,
        subject="Thanks for visiting",
        message=(
            f"Thanks for visiting {appointment.barber}! "
            "Leave a review in the app to share your experience."
        ),
    )


@receiver(review_created)
def _notify_review_created(sender, review, **kwargs):
    from .services import notificationService
    notificationService.send_push(
        user=review.barber,
        title="New Review",
        body=f"{review.customer} gave you {review.rating}★.",
        related_object=review,
    )
    notificationService.send_email(
        user=review.barber,
        subject="You've got a new review",
        message=f"{review.customer} gave you {review.rating} out of 5 stars.",
    )
