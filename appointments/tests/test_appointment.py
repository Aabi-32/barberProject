


from datetime import date, datetime, time

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from ..factories import AppointmentFactory , TimeslotsFactory , WorkingHoursFactory 
from Auth.factories import UserFactory , BarberFactory


from ..models import  Timeslots, WorkingHours
from ..services import appointmentService, timeslotService, workingHoursService
from ..services.exceptions import (
    BarberTimeslotMismatchException,
    InvalidAppointmentTransitionException,
    TimeslotAlreadyBookedException,
    TimeslotHasActiveAppointmentException,
)

User = get_user_model()


def make_timeslot(barber, working_hours, start_time=time(10, 0), end_time=time(11, 0), on_date=None):
  
    on_date = on_date or timezone.localdate()
    return Timeslots.objects.create(
        barber=barber,
        working_hours=working_hours,
        date=on_date,
        start_datetime=timezone.make_aware(datetime.combine(on_date, start_time)),
        end_datetime=timezone.make_aware(datetime.combine(on_date, end_time)),
    )


class AppointmentServiceTests(TestCase):
  

    def setUp(self):
      
        self.customer = UserFactory()
        self.barber = BarberFactory()
        self.timeslot = TimeslotsFactory(barber = self.barber)

    def test_book_appointment_creates_pending_appointment(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )

        self.assertEqual(appointment.customer, self.customer)
        self.assertEqual(appointment.barber, self.barber)
        self.assertEqual(appointment.timeslot, self.timeslot)
        self.assertEqual(appointment.status, 'pending')

    def test_book_appointment_marks_timeslot_as_booked(self):
        appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )

        # `book_appointment` fetches its own copy of the timeslot internally,
        # so our in-memory `self.timeslot` is now stale — it still reports
        # `is_booked=False` in Python even though the DB row was flipped to
        # True by `Appointments.save()`. Always refresh before asserting.
        self.timeslot.refresh_from_db()
        self.assertTrue(self.timeslot.is_booked)

    def test_cannot_double_book_the_same_timeslot(self):
        appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )

        second_customer = User.objects.create_user(
            email='customer2@example.com',
            password='password123', role='customer',
        )

        with self.assertRaises(TimeslotAlreadyBookedException):
            appointmentService.book_appointment(
                timeslot_id=self.timeslot.id, customer=second_customer, barber_id=self.barber.id,
            )

    def test_cannot_book_timeslot_under_the_wrong_barber(self):
        other_barber = User.objects.create_user(
            email='barber2@example.com',
            password='password123', role='barber',
        )

        with self.assertRaises(BarberTimeslotMismatchException):
            appointmentService.book_appointment(
                timeslot_id=self.timeslot.id, customer=self.customer, barber_id=other_barber.id,
            )

    def test_cannot_book_with_an_inactive_barber(self):
        self.barber.is_active = False
        self.barber.save(update_fields=['is_active'])

        with self.assertRaises(Exception):
            appointmentService.book_appointment(
                timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
            )

    def test_confirm_appointment_from_pending(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )

        confirmed = appointmentService.confirm_appointment(appointment)

        self.assertEqual(confirmed.status, 'confirmed')

    def test_cannot_confirm_an_already_confirmed_appointment(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )
        appointmentService.confirm_appointment(appointment)

        with self.assertRaises(InvalidAppointmentTransitionException):
            appointmentService.confirm_appointment(appointment)

    def test_cannot_confirm_a_cancelled_appointment(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )
        appointmentService.cancel_appointment(appointment)

        with self.assertRaises(InvalidAppointmentTransitionException):
            appointmentService.confirm_appointment(appointment)

    def test_cancel_appointment_from_pending(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )

        cancelled = appointmentService.cancel_appointment(appointment)

        self.assertEqual(cancelled.status, 'cancelled')

    def test_cannot_cancel_an_already_cancelled_appointment(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )
        appointmentService.cancel_appointment(appointment)

        with self.assertRaises(InvalidAppointmentTransitionException):
            appointmentService.cancel_appointment(appointment)

    def test_complete_appointment_from_pending(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )

        completed = appointmentService.complete_appointment(appointment)

        self.assertEqual(completed.status, 'completed')

    def test_cannot_complete_a_cancelled_appointment(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )
        appointmentService.cancel_appointment(appointment)

        with self.assertRaises(InvalidAppointmentTransitionException):
            appointmentService.complete_appointment(appointment)

    def test_get_user_appointments_returns_appointments_for_either_side(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )

        self.assertIn(appointment, appointmentService.get_user_appointments(self.customer))
        self.assertIn(appointment, appointmentService.get_user_appointments(self.barber))

    def test_appointment_history_only_includes_finished_statuses(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )

        # Still pending: should not show up in history yet.
        self.assertNotIn(appointment, appointmentService.appointment_history(self.customer))

        appointmentService.cancel_appointment(appointment)

        self.assertIn(appointment, appointmentService.appointment_history(self.customer))


class TimeslotServiceTests(TestCase):
    """Covers timeslotService: availability lookups and barber-side blocking."""

    def setUp(self):
        self.customer = UserFactory()
        self.barber = BarberFactory()
        self.timeslot = TimeslotsFactory.create_batch(5, barber = self.barber)
        self.targetSlot = self.timeslot[0]

    def test_get_available_timeslots_excludes_booked_slots(self):
        booked_slot = TimeslotsFactory(is_booked= False)
        booked_slot.is_booked = True
        booked_slot.save(update_fields=['is_booked'])

        available = timeslotService.get_available_timeslots(self.barber.id, timezone.localdate())

        self.assertIn(self.targetSlot, available)
        self.assertNotIn(booked_slot, available)

    def test_get_available_timeslots_requires_barber_and_date(self):
        self.assertFalse(timeslotService.get_available_timeslots(None, timezone.localdate()).exists())
        self.assertFalse(timeslotService.get_available_timeslots(self.barber.id, None).exists())

    def test_block_timeslot_marks_it_unavailable(self):
        blocked = timeslotService.block_timeslot(timeslot_id=self.targetSlot.id, barber=self.barber)

        self.assertTrue(blocked.is_booked)

    def test_blocking_cancels_any_pending_appointment_on_the_slot(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.targetSlot.id, customer=self.customer, barber_id=self.barber.id,
        )

        timeslotService.block_timeslot(timeslot_id=self.targetSlot.id, barber=self.barber)

        appointment.refresh_from_db()
        self.assertEqual(appointment.status, 'cancelled')

    def test_cannot_block_a_slot_with_a_confirmed_appointment(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.targetSlot.id, customer=self.customer, barber_id=self.barber.id,
        )
        appointment.status = 'confirmed'
        appointment.save(update_fields=['status'])

        with self.assertRaises(TimeslotHasActiveAppointmentException):
            timeslotService.block_timeslot(timeslot_id=self.targetSlot.id, barber=self.barber)


class WorkingHoursServiceTests(TestCase):
    """Covers workingHoursService.sync_timeslots — the generator that turns a
    weekly schedule into concrete Timeslots rows."""

    def setUp(self):
        self.barber = BarberFactory()

    def test_sync_creates_slots_only_on_the_matching_weekday(self):
      
        today = date.today()
        working_hours = WorkingHours.objects.create(
            barber=self.barber, day_of_week=today.weekday(),
            start_time=time(9, 0), end_time=time(10, 0),
        )

        created = workingHoursService.sync_timeslots(barber=self.barber, working_hour=working_hours)

        self.assertTrue(all(slot.date.weekday() == today.weekday() for slot in created))
        self.assertTrue(Timeslots.objects.filter(barber=self.barber, date=today).exists())

    def test_sync_on_day_off_only_deletes_and_creates_nothing(self):
        today = date.today()
        working_hours = WorkingHours.objects.create(
            barber=self.barber, day_of_week=today.weekday(),
            start_time=time(9, 0), end_time=time(10, 0),
        )
        workingHoursService.sync_timeslots(barber=self.barber, working_hour=working_hours)

        working_hours.is_day_off = True
        working_hours.save(update_fields=['is_day_off'])
        created = workingHoursService.sync_timeslots(barber=self.barber, working_hour=working_hours)

        self.assertEqual(created, [])
        self.assertFalse(Timeslots.objects.filter(barber=self.barber, working_hours=working_hours).exists())

    def test_sync_does_not_touch_already_booked_slots(self):
        today = date.today()
        working_hours = WorkingHours.objects.create(
            barber=self.barber, day_of_week=today.weekday(),
            start_time=time(9, 0), end_time=time(10, 0),
        )
        workingHoursService.sync_timeslots(barber=self.barber, working_hour=working_hours)

        booked_slot = Timeslots.objects.filter(barber=self.barber, date=today).first()
        booked_slot.is_booked = True
        booked_slot.save(update_fields=['is_booked'])

        # Re-running sync with a changed schedule must not delete the booked
        # slot, even though it deletes/regenerates everything else.
        working_hours.end_time = time(11, 0)
        working_hours.save(update_fields=['end_time'])
        workingHoursService.sync_timeslots(barber=self.barber, working_hour=working_hours)

        self.assertTrue(Timeslots.objects.filter(id=booked_slot.id).exists())
