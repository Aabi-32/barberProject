from django.test import TestCase
from ..models import Notification
from unittest.mock import patch
from ..services import notificationService 
from appointments.services import appointmentService

from Auth.factories import UserFactory , BarberFactory , DeviceTokenFactory
from appointments.factories import TimeslotsFactory , AppointmentFactory


class NottificationServiceTest(TestCase):
       
    def setUp(self):
    
        self.customer= UserFactory()
        self.barber = BarberFactory()
        self.timeslot = TimeslotsFactory(barber = self.barber)
        self.appointment_data= {
              "barber_id": self.barber.id , 
              "customer":self.customer,
              "timeslot_id":self.timeslot.id,
        }

  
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

      with self.captureOnCommitCallbacks(execute=True):
          appointmentService.book_appointment(**self.appointment_data)
          

      self.assertEqual(mock_send.call_count, 2)

      all_list= mock_send.call_args_list
      
      barber=all_list[0][0][0]

      #self.assertEqual(barber.token, device2.token)
      self.assertEqual(barber.notification.title, 'appointment creation ')

      customer = all_list[1][0][0]

      #self.assertEqual(customer.token, device.token)
      self.assertEqual(customer.notification.title, 'appointment creation ')


    
