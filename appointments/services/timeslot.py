from django.db import transaction
from django.db.models import Prefetch
from django.utils import timezone

from ..models import ACTIVE_APPOINTMENT_STATUSES, Appointments, Timeslots
from .exceptions import TimeslotHasActiveAppointmentException, TimeslotNotFoundException

# Statuses that make a timeslot impossible to block — the customer has a
# confirmed or completed appointment on it, so the barber cannot reclaim it.
CANNOT_BLOCK_STATUSES = ('confirmed', 'completed')


class timeslotService:

    @staticmethod
    def get_available_timeslots(barber_id, date):
        
        if not barber_id or not date:
            return Timeslots.objects.none()

        return (
            Timeslots.objects
            .filter(barber_id=barber_id, date=date, is_booked=False)
            .select_related('working_hours')
        )

    @staticmethod
    def get_barber_schedule(barber):
       
        today = timezone.localdate()
        return (
            Timeslots.objects
            .filter(barber=barber, date=today)
            .select_related('working_hours')
            .prefetch_related(
                Prefetch(
                    'appointments',
                    queryset=Appointments.objects.filter(status__in=ACTIVE_APPOINTMENT_STATUSES),
                )
            )
        )

    @staticmethod
    @transaction.atomic
    def block_timeslot(timeslot_id, barber):
        
        try:
            timeslot = (
                Timeslots.objects
                .select_for_update()
                .get(id=timeslot_id, barber=barber)
            )
        except Timeslots.DoesNotExist:
            raise TimeslotNotFoundException()

        # Cannot block if there is already a confirmed or completed appointment
        blocking_appointment = Appointments.objects.filter(
            timeslot=timeslot,
            status__in=CANNOT_BLOCK_STATUSES,
        ).first()

        if blocking_appointment:
            raise TimeslotHasActiveAppointmentException(blocking_appointment.status)

        # Cancel any pending appointment on this slot before blocking
        Appointments.objects.filter(timeslot=timeslot, status='pending').update(status='cancelled')

        timeslot.is_booked = True
        timeslot.save(update_fields=['is_booked'])
        return timeslot
