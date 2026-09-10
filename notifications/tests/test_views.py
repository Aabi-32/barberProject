from rest_framework.test import APITestCase , APIClient 
from django.test import TransactionTestCase
from unittest.mock import patch
from django.urls import reverse
from rest_framework import status

from notifications.services.notification import notificationService
from Auth.models import DeviceToken
from Auth.factories import UserFactory , BarberFactory , DeviceTokenFactory
from appointments.factories import TimeslotsFactory , AppointmentFactory
from appointments.services import appointmentService


class TestNottificationEndpoints(APITestCase):
   
   def setUp(self):
      self.client = APIClient()
      self.customer= UserFactory()
      self.stranger = UserFactory()
      self.barber = BarberFactory()
      self.targetslot= TimeslotsFactory(barber = self.barber)
      self.timeslot = TimeslotsFactory.create_batch(3)

      self.appointment_data = {
            'barber_id': self.barber.id,
            'customer': self.customer,
            'timeslot_id': self.targetslot.id,
           
        }
      
   
   def test_list_requires_authentication(self):
      url = reverse('notification-list')

      response = self.client.get(url)

      self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


   def test_nottification_get_gives_loggged_in_user(self):

      with self.captureOnCommitCallbacks(execute=True):
        appointmentService.book_appointment(**self.appointment_data)

      

      self.client.force_authenticate(user=self.customer)

      
      url = reverse('notification-list')

      response = self.client.get(url)

      self.assertEqual(len(response.data), 1)
       
      for item in response.data:

         self.assertEqual(item['recipient'], self.customer.id)


   def test_retriev_returns_404_for_someone_else_nott(self):

      with self.captureOnCommitCallbacks(execute=True):
       appointmentService.book_appointment(**self.appointment_data)

      notification = notificationService.get_user_notifications(self.customer)
      
      first = notification[0]

     
      self.client.force_authenticate(user=self.stranger)



      url = reverse('notification-detail', args=[first.id])

      response = self.client.get(url)

      self.assertEqual(response.status_code , status.HTTP_404_NOT_FOUND)
   
   
   def test_read_endpoint(self):

      with self.captureOnCommitCallbacks(execute=True):
        appointmentService.book_appointment(**self.appointment_data)

      first = notificationService.get_user_notifications(user=self.customer)[0]


      
      self.client.force_authenticate(user=self.customer)

      url = reverse('notification-read', args=[first.id])

      response = self.client.patch(url)

      self.assertEqual(response.status_code, status.HTTP_200_OK)

      first.refresh_from_db()

      self.assertTrue(first.is_read)

   @patch('notifications.services.notification._init_firebase') 
   @patch('firebase_admin.messaging.send')
   def test_mark_all_endpoint(self, send_mock , mock_firebase):
     
     appointment_temp_data = {
                 'barber_id': self.barber.id,
                 'customer': self.stranger,
                 'timeslot_id': self.targetslot.id,
                
             }
     with self.captureOnCommitCallbacks(execute=True):
         appointmentService.book_appointment(**appointment_temp_data)

     barber_nottif = notificationService.get_user_notifications(user=self.barber)
     stranger_nottif = notificationService.get_user_notifications(user=self.stranger)
   
     self.client.force_authenticate(user= self.barber)

     url = reverse('notification-mark-all-read')

     self.client.post(url)

     for note in barber_nottif:
        note.refresh_from_db()
        self.assertTrue(note.is_read)

     for note in stranger_nottif:
        note.refresh_from_db()
        self.assertFalse(note.is_read)   

   def test_device_token_get_created(self):

      self.client.force_authenticate(user=self.barber)

      url = reverse('device-token')

      payload =  {"token": "123456788999"  , "device_type":"android"}

      response = self.client.post(url, data=payload)

      self.assertEqual(response.status_code , status.HTTP_201_CREATED)

      self.assertEqual(response.data['device_type'], 'android')

      device = DeviceToken.objects.filter(user=self.barber).exists()

      self.assertTrue(device)

      
   def test_device_delete_works_on_logged_in_user(self):

      DeviceTokenFactory(user=self.customer)

      self.client.force_authenticate(user= self.customer)

      url = reverse('device-token')

      response = self.client.delete(url)

      self.assertEqual(response.status_code , status.HTTP_204_NO_CONTENT)

      device = DeviceToken.objects.filter(user=self.customer).exists()
      
      self.assertFalse(device)
      

   



      
      
   

      







