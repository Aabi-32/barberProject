from datetime import timedelta

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from ..factories import UserFactory
from ..models import User


class RegisterTests(APITestCase):

    def setUp(self):
        self.client = APIClient()

    def test_register_creates_user_and_issues_tokens(self):
        url = reverse('register')

        response = self.client.post(url, {
            'email': 'new@example.com',
            'password': 'a-strong-passw0rd',
            'first_name': 'New',
            'last_name': 'User',
        })

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        user = User.objects.get(email='new@example.com')
        self.assertEqual(user.role, 'customer')
        self.assertNotEqual(user.password, 'a-strong-passw0rd')
        self.assertTrue(user.check_password('a-strong-passw0rd'))

    def test_register_ignores_role_in_payload(self):
        url = reverse('register')

        response = self.client.post(url, {
            'email': 'sneaky@example.com', 'password': 'a-strong-passw0rd', 'role': 'admin',
        })

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email='sneaky@example.com')
        self.assertEqual(user.role, 'customer')

    def test_register_rejects_duplicate_email(self):
        UserFactory(email='taken@example.com')
        url = reverse('register')

        response = self.client.post(url, {'email': 'taken@example.com', 'password': 'a-strong-passw0rd'})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_rejects_weak_password(self):
        url = reverse('register')

        response = self.client.post(url, {'email': 'weak@example.com', 'password': '12345678'})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password', response.data)


class LoginTests(APITestCase):

    def setUp(self):
        self.client = APIClient()
        self.user = UserFactory(email='login@example.com', password='a-strong-passw0rd')

    def test_login_returns_tokens_for_correct_credentials(self):
        url = reverse('token_obtain_pair')

        response = self.client.post(url, {'email': 'login@example.com', 'password': 'a-strong-passw0rd'})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_login_rejects_wrong_password(self):
        url = reverse('token_obtain_pair')

        response = self.client.post(url, {'email': 'login@example.com', 'password': 'wrong-password'})

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_rejects_unknown_email(self):
        url = reverse('token_obtain_pair')

        response = self.client.post(url, {'email': 'nobody@example.com', 'password': 'a-strong-passw0rd'})

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_refresh_issues_new_access_token(self):
        login_response = self.client.post(
            reverse('token_obtain_pair'), {'email': 'login@example.com', 'password': 'a-strong-passw0rd'},
        )

        response = self.client.post(reverse('token_refresh'), {'refresh': login_response.data['refresh']})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)


class ProtectedEndpointTests(APITestCase):

    def setUp(self):
        self.client = APIClient()
        self.user = UserFactory(email='me@example.com', password='a-strong-passw0rd')

    def test_rejects_missing_token(self):
        response = self.client.get(reverse('me'))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_rejects_garbage_token(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer garbage')

        response = self.client.get(reverse('me'))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_rejects_expired_token(self):
        token = AccessToken.for_user(self.user)
        token.set_exp(lifetime=timedelta(seconds=-1))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

        response = self.client.get(reverse('me'))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_accepts_valid_token(self):
        token = AccessToken.for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

        response = self.client.get(reverse('me'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'me@example.com')


class MeEndpointTests(APITestCase):

    def setUp(self):
        self.client = APIClient()
        self.user = UserFactory(email='profile@example.com', password='a-strong-passw0rd')
        self.client.force_authenticate(user=self.user)

    def test_get_returns_authenticated_users_profile(self):
        response = self.client.get(reverse('me'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'profile@example.com')

    def test_patch_updates_allowed_fields(self):
        response = self.client.patch(reverse('me'), {
            'first_name': 'Updated', 'last_name': 'Name',
            'phone_number': '555-1234', 'profile_photo_url': 'https://example.com/photo.jpg',
        })

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Updated')
        self.assertEqual(self.user.phone_number, '555-1234')
        self.assertEqual(self.user.profile_photo_url, 'https://example.com/photo.jpg')

    def test_patch_ignores_role_is_active_and_email(self):
        response = self.client.patch(reverse('me'), {
            'role': 'admin', 'is_active': False, 'email': 'other@example.com',
        })

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, 'customer')
        self.assertTrue(self.user.is_active)
        self.assertEqual(self.user.email, 'profile@example.com')
