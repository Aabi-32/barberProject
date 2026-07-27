
from datetime import datetime, time

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from ..models import Timeslots, WorkingHours
from ..services import appointmentService
from Auth.factories import UserFactory , BarberFactory 
from ..factories import AppointmentFactory , TimeslotsFactory , WorkingHoursFactory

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


class AppointmentEndpointTests(APITestCase):
    

    def setUp(self):
        self.client = APIClient()
        self.customer = UserFactory()
        self.barber = BarberFactory()
        self.timeslot = TimeslotsFactory(barber= self.barber)

    def test_list_requires_authentication(self):
      
        url = reverse('appointment-list')

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_customer_can_create_appointment(self):
        self.client.force_authenticate(user=self.customer)
        url = reverse('appointment-list')

        response = self.client.post(url, {'timeslot': str(self.timeslot.id), 'barber': str(self.barber.id)})

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], 'pending')
        self.assertEqual(response.data['customer'], self.customer.id)

    def test_create_returns_400_for_an_already_booked_timeslot(self):
        appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )
        other_customer = User.objects.create_user(
            email='customer2@example.com',
            password='password123', role='customer',
        )
        self.client.force_authenticate(user=other_customer)
        url = reverse('appointment-list')

        response = self.client.post(url, {'timeslot': str(self.timeslot.id), 'barber': str(self.barber.id)})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)

    def test_list_only_returns_the_authenticated_users_own_appointments(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )
        stranger = UserFactory()
        self.client.force_authenticate(user=stranger)
        url = reverse('appointment-list')

        response = self.client.get(url)

        returned_ids = [item['id'] for item in response.data]
        self.assertNotIn(str(appointment.id), returned_ids)

    def test_retrieve_returns_404_for_someone_elses_appointment(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )
        stranger = UserFactory()
        self.client.force_authenticate(user=stranger)
        url = reverse('appointment-detail', args=[appointment.id])

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_barber_can_confirm_a_pending_appointment(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )
        self.client.force_authenticate(user=self.barber)
        url = reverse('appointment-confirm', args=[appointment.id])

        response = self.client.patch(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, 'confirmed')

    def test_customer_cannot_confirm_their_own_appointment(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )
        self.client.force_authenticate(user=self.customer)
        url = reverse('appointment-confirm', args=[appointment.id])

        response = self.client.patch(url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, 'pending')

    def test_confirm_endpoint_rejects_a_second_confirm(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )
        appointmentService.confirm_appointment(appointment)
        self.client.force_authenticate(user=self.barber)
        url = reverse('appointment-confirm', args=[appointment.id])

        response = self.client.patch(url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cancel_endpoint_cancels_a_pending_appointment(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )
        self.client.force_authenticate(user=self.customer)
        url = reverse('appointment-cancel', args=[appointment.id])

        response = self.client.post(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, 'cancelled')

    def test_cancel_endpoint_rejects_a_second_cancel(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )
        appointmentService.cancel_appointment(appointment)
        self.client.force_authenticate(user=self.customer)
        url = reverse('appointment-cancel', args=[appointment.id])

        response = self.client.post(url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_status_endpoint_reports_current_status(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )
        self.client.force_authenticate(user=self.customer)
        url = reverse('appointment-status', args=[appointment.id])

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'pending')

    def test_booking_history_only_shows_finished_appointments(self):
        appointment = appointmentService.book_appointment(
            timeslot_id=self.timeslot.id, customer=self.customer, barber_id=self.barber.id,
        )
        self.client.force_authenticate(user=self.customer)
        url = reverse('appointment-booking-history')

        # Still pending: shouldn't appear yet.
        response = self.client.get(url)
        self.assertEqual(response.data, [])

        appointmentService.cancel_appointment(appointment)

        response = self.client.get(url)
        returned_ids = [item['id'] for item in response.data]
        self.assertIn(str(appointment.id), returned_ids)


class TimeslotEndpointTests(APITestCase):
    """Exercises the `/timeslots/` viewset (router basename='timeslot')."""

    def setUp(self):
        self.client = APIClient()
        self.customer = UserFactory()
        self.barber = BarberFactory()
        self.timeslot = TimeslotsFactory(barber = self.barber)

    def test_list_requires_barber_id_and_date_query_params(self):
        self.client.force_authenticate(user=self.customer)
        url = reverse('timeslot-list')

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_returns_available_slots_for_a_barber_and_date(self):
        self.client.force_authenticate(user=self.customer)
        url = reverse('timeslot-list')

        response = self.client.get(url, {'barber_id': str(self.barber.id), 'date': str(timezone.localdate())})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_my_schedule_is_forbidden_for_customers(self):
        self.client.force_authenticate(user=self.customer)
        url = reverse('timeslot-my-schedule')

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_my_schedule_returns_the_barbers_own_slots(self):
        self.client.force_authenticate(user=self.barber)
        url = reverse('timeslot-my-schedule')

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_block_is_forbidden_for_customers(self):
        self.client.force_authenticate(user=self.customer)
        url = reverse('timeslot-block', args=[self.timeslot.id])

        response = self.client.patch(url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_barber_can_block_their_own_timeslot(self):
        self.client.force_authenticate(user=self.barber)
        url = reverse('timeslot-block', args=[self.timeslot.id])

        response = self.client.patch(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.timeslot.refresh_from_db()
        self.assertTrue(self.timeslot.is_booked)


class WorkingHoursEndpointTests(APITestCase):
    

    def setUp(self):
        self.client = APIClient()
        self.customer = UserFactory()
        self.barber = BarberFactory()

    def test_customers_cannot_create_working_hours(self):
        self.client.force_authenticate(user=self.customer)
        url = reverse('working-hours-list')

        response = self.client.post(url, {'day_of_week': 0, 'start_time': '09:00:00', 'end_time': '17:00:00'})

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_barber_can_create_working_hours(self):
        self.client.force_authenticate(user=self.barber)
        url = reverse('working-hours-list')

        response = self.client.post(url, {'day_of_week': 0, 'start_time': '09:00:00', 'end_time': '17:00:00'})

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(WorkingHours.objects.filter(barber=self.barber, day_of_week=0).exists())

    def test_end_time_before_start_time_is_rejected(self):
        self.client.force_authenticate(user=self.barber)
        url = reverse('working-hours-list')

        response = self.client.post(url, {'day_of_week': 0, 'start_time': '17:00:00', 'end_time': '09:00:00'})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('end_time', response.data)

    def test_creating_working_hours_generates_timeslots(self):
        self.client.force_authenticate(user=self.barber)
        url = reverse('working-hours-list')
        today = timezone.localdate()

        self.client.post(url, {'day_of_week': today.weekday(), 'start_time': '09:00:00', 'end_time': '10:00:00'})

        self.assertTrue(Timeslots.objects.filter(barber=self.barber, date=today).exists())
