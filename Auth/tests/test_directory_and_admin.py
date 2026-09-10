from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from appointments.factories import AppointmentFactory
from reviews.models import Reviews

from ..factories import BarberFactory, UserFactory


class BarbersDirectoryTests(APITestCase):

    def setUp(self):
        self.client = APIClient()
        self.customer = UserFactory()
        self.barber = BarberFactory()

    def test_list_requires_authentication(self):
        url = reverse('barber-list')

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_only_includes_active_barbers_with_a_profile(self):
        inactive_barber = BarberFactory(is_active=False)
        profileless_barber = BarberFactory(profile=None)
        self.client.force_authenticate(user=self.customer)
        url = reverse('barber-list')

        response = self.client.get(url)

        returned_ids = [item['id'] for item in response.data]
        self.assertIn(str(self.barber.id), returned_ids)
        self.assertNotIn(str(inactive_barber.id), returned_ids)
        self.assertNotIn(str(profileless_barber.id), returned_ids)
        self.assertNotIn(str(self.customer.id), returned_ids)

    def test_list_includes_bio_and_rating(self):
        appointment = AppointmentFactory(barber=self.barber, customer=self.customer, completed=True)
        Reviews.objects.create(appointment=appointment, rating=4)
        self.client.force_authenticate(user=self.customer)
        url = reverse('barber-list')

        response = self.client.get(url)

        entry = next(item for item in response.data if item['id'] == str(self.barber.id))
        self.assertEqual(entry['bio'], self.barber.barber_profile.bio)
        self.assertEqual(entry['average_rating'], 4.0)
        self.assertEqual(entry['review_count'], 1)

    def test_retrieve_a_single_barber(self):
        self.client.force_authenticate(user=self.customer)
        url = reverse('barber-detail', args=[self.barber.id])

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], str(self.barber.id))


class AdminUsersTests(APITestCase):

    def setUp(self):
        self.client = APIClient()
        self.customer = UserFactory()
        self.barber = BarberFactory()
        self.admin = UserFactory(role='admin')
        self.superuser = UserFactory(is_superuser=True)

    def test_requires_authentication(self):
        url = reverse('admin-user-list')

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_non_admin_is_forbidden(self):
        self.client.force_authenticate(user=self.customer)
        url = reverse('admin-user-list')

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_list_all_users(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('admin-user-list')

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        returned_ids = [item['id'] for item in response.data]
        self.assertIn(str(self.customer.id), returned_ids)
        self.assertIn(str(self.barber.id), returned_ids)

    def test_superuser_without_admin_role_is_allowed(self):
        self.client.force_authenticate(user=self.superuser)
        url = reverse('admin-user-list')

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_can_deactivate_a_user(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('admin-user-detail', args=[self.customer.id])

        response = self.client.patch(url, {'is_active': False})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.customer.refresh_from_db()
        self.assertFalse(self.customer.is_active)

    def test_admin_can_change_a_users_role(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('admin-user-detail', args=[self.customer.id])

        response = self.client.patch(url, {'role': 'barber'})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.role, 'barber')

    def test_email_cannot_be_changed_through_admin_endpoint(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('admin-user-detail', args=[self.customer.id])
        original_email = self.customer.email

        self.client.patch(url, {'email': 'new@example.com'})

        self.customer.refresh_from_db()
        self.assertEqual(self.customer.email, original_email)
