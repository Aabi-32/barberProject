from django.test import TestCase
from ..models import Notification
from unittest.mock import patch
from ..services import notificationService

from Auth.factories import UserFactory , BarberFactory , DeviceTokenFactory
from appointments.factories import TimeslotsFactory , AppointmentFactory


class NottificationServiceTest(TestCase):
       
    def setUp(self):
    
        self.customer= UserFactory()
        self.barber = BarberFactory()
        self.timeslot = TimeslotsFactory(barber = self.barber)

  
    @patch('notifications.services.notification._init_firebase') 
    @patch('firebase_admin.messaging.send')
    def test_notification_service_use_the_mock(self, mock_send , mock_init):
        
        device = DeviceTokenFactory()
        
        notificationService.send_push(device.user, 'hi', 'bodie' , data={'appointment_id': 43})
        
        mock_init.assert_called_once()
        mock_send.assert_called_once()

        send_massage = mock_send.call_args[0][0]

        self.assertEqual(send_massage.notification.title , 'hi')
        self.assertEqual(send_massage.token, device.token)
    @patch('notifications.services.notification._init_firebase') 
    @patch('firebase_admin.messaging.send')
    def test_endpoint_calls_the_mock(self, mock_send , mock_init):
      
      device = DeviceTokenFactory(user=self.customer)
      device2 = DeviceTokenFactory(user=self.barber)
      
      self.appointment = AppointmentFactory(
         barber= self.barber , 
         customer=self.customer,
         timeslot=self.timeslot,
         )
   
      self.assertEqual(mock_send.call_count, 2)

      all_list= mock_send.call_args_list
      
      barber=all_list[0][0][0]

      self.assertEqual(barber.token, device2.token)
      self.assertEqual(barber.notification.title, 'New Booking')

      customer = all_list[1][0][0]

      self.assertEqual(customer.token, device.token)
      self.assertEqual(customer.notification.title, 'Booking Received')


    
