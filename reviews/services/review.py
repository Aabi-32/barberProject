from django.db import transaction

from appointments.models import Appointments
from ..tasks import send_reviews_task_push

from ..models import Reviews
from .exceptions import (
    AppointmentNotCompletedException,
    AppointmentNotFoundException,
    NotYourAppointmentException,
    ReviewAlreadyExistsException,
)


class reviewService:

    @staticmethod
    @transaction.atomic()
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

        reviews= Reviews.objects.create(
            appointment=appointment,
            rating=rating,
            comments=comments,
        )
        barber_id = reviews.appointment.barber_id

        transaction.on_commit(
            lambda:    send_reviews_task_push.delay(
                            user_id=barber_id,
                            title="New Review",
                            body=f"{reviews.customer} gave you {reviews.rating}★.",
                            related_object_id=reviews.id
                    )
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

   