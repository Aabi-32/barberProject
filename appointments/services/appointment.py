from django.db import transaction
from django.db.models import Q

from ..models import ACTIVE_APPOINTMENT_STATUSES, Appointments, Timeslots
from .exceptions import (
    AppointmentException,
    BarberTimeslotMismatchException,
    InvalidAppointmentTransitionException,
    TimeslotAlreadyBookedException,
    TimeslotNotFoundException,
)

COMPLETED_APPOINTMENT_STATUSES = ('completed', 'cancelled', 'no_show')


class appointmentService:

    @staticmethod
    def get_all_appointments():
        return Appointments.objects.all()

    @staticmethod
    def get_user_appointments(user):
        return Appointments.objects.filter(Q(barber=user) | Q(customer=user))

    @staticmethod
    @transaction.atomic
    def book_appointment(timeslot_id, customer, barber_id):
        try:
            timeslot = (
                Timeslots.objects
                .select_for_update()
                .select_related('barber')
                .get(id=timeslot_id)
            )
        except Timeslots.DoesNotExist:
            raise TimeslotNotFoundException()

        if timeslot.is_booked:
            raise TimeslotAlreadyBookedException(timeslot.start_datetime)

        if str(timeslot.barber_id) != str(barber_id):
            raise BarberTimeslotMismatchException()

        if not timeslot.barber.is_active:
            raise AppointmentException("This barber is no longer active in the system.")

        return Appointments.objects.create(
            customer=customer,
            barber=timeslot.barber,
            timeslot=timeslot,
        )

    @staticmethod
    @transaction.atomic
    def confirm_appointment(appointment):
        if appointment.status != 'pending':
            raise InvalidAppointmentTransitionException(appointment.status, 'confirm')

        appointment.status = 'confirmed'
        appointment.save(update_fields=['status', 'updated_at'])
        return appointment

    @staticmethod
    @transaction.atomic
    def cancel_appointment(appointment):
        if appointment.status not in ACTIVE_APPOINTMENT_STATUSES:
            raise InvalidAppointmentTransitionException(appointment.status, 'cancel')

        appointment.status = 'cancelled'
        appointment.save(update_fields=['status', 'updated_at'])
        return appointment

    @staticmethod
    @transaction.atomic
    def complete_appointment(appointment):
        if appointment.status not in ACTIVE_APPOINTMENT_STATUSES:
            raise InvalidAppointmentTransitionException(appointment.status, 'complete')

        appointment.status = 'completed'
        appointment.save(update_fields=['status', 'updated_at'])
        return appointment

    @staticmethod
    def appointment_status(appointment):
        return appointment.status

    @staticmethod
    def appointment_history(user):
        return Appointments.objects.filter(
            Q(barber=user) | Q(customer=user),
            status__in=COMPLETED_APPOINTMENT_STATUSES,
        )
