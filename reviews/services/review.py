from appointments.models import Appointments
from ..models import Reviews
from .exceptions import (
    AppointmentNotFoundException,
    AppointmentNotCompletedException,
    NotYourAppointmentException,
    ReviewAlreadyExistsException,
)


class reviewService:

    @staticmethod
    def create_review(appointment_id, customer, rating, comments=''):
        try:
            appointment = (
                Appointments.objects
                .select_related('barber', 'customer')
                .get(pk=appointment_id)
            )
        except Appointments.DoesNotExist:
            raise AppointmentNotFoundException()

        if appointment.customer != customer:
            raise NotYourAppointmentException()

        if appointment.status != 'completed':
            raise AppointmentNotCompletedException()

        if Reviews.objects.filter(appointment=appointment).exists():
            raise ReviewAlreadyExistsException()

        return Reviews.objects.create(
            appointment=appointment,
            rating=rating,
            comments=comments,
        )

    @staticmethod
    def get_barber_reviews(barber_id):
        return (
            Reviews.objects
            .filter(appointment__barber_id=barber_id)
            .select_related('appointment__customer', 'appointment__barber')
            .order_by('-created_at')
        )

    @staticmethod
    def get_customer_reviews(customer):
        return (
            Reviews.objects
            .filter(appointment__customer=customer)
            .select_related('appointment__barber')
            .order_by('-created_at')
        )
