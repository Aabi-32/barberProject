from datetime import timedelta

from rest_framework.test import APIClient , APITestCase
from rest_framework import  status
from django.urls import reverse
from ..factories import UserFactory , BarberFactory
from rest_framework_simplejwt.tokens import AccessToken
from ..models import PasswordOTPReset , User
from django.utils import timezone



class TestPasswordResetRequest(APITestCase):

    def setUp(self):
        self.client= APIClient()
        self.user = UserFactory()
        self.barber= BarberFactory()

    def test_email_is_required(self):
        url = reverse('reset_password')    
        response = self.client.post(url , {"name": "ahmed"})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST )

    def test_invalid_user_is_rejected(self):
        url = reverse('reset_password')

        response =self.client.post(url, {"email": "abdis"})  

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'] ,"Email will be send if this email is registered")

    def test_otp_generated_for_correct_user(self):
        url = reverse('reset_password')

        response =self.client.post(url, {"email": self.user.email}) 

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'] ,"Email will be send if this email is registered") 

        from Auth.models import PasswordOTPReset
        otp_record = PasswordOTPReset.objects.get(user=self.user)
        self.assertIsNotNone(otp_record.reset_number)
        self.assertTrue(otp_record.reset_number.isdigit())
        self.assertFalse(otp_record.is_used)
        self.assertEqual(len(otp_record.reset_number),6)


 


class TestConfirmOtpPassword(APITestCase):
    def setUp(self):
        self.client= APIClient()
        self.user = UserFactory()
        self.barber= BarberFactory()

    def test_non_user_never_get_otp_confirm(self):
        url = reverse('confirm_reset')
        #create a otp 
        otp = PasswordOTPReset.objects.create(
            user= self.user,
            reset_number= 123456

        )
        response = self.client.post(url, {"email": "andi1323" ,  "otp_number": otp.reset_number, "new_password": "12345678"})

        self.assertEqual(response.data["error"], "user not found")
        
    def test_non_otp_owners_never_pass(self):
        url = reverse('confirm_reset')
        #create a otp 
        otp = PasswordOTPReset.objects.create(
            user= self.user,
            reset_number= 123456
        )
        response = self.client.post(url, {"email": self.barber ,  "otp_number": otp.reset_number, "new_password": "12345678"})

        self.assertEqual(response.data["error"], "the otp is not valid")
    
    def test_mistmatch_otps_are_rejected(self):
            url = reverse('confirm_reset')
                #create a otp 
            PasswordOTPReset.objects.create(
                    user= self.barber,
                    reset_number= 123456
                )
            response = self.client.post(url, {"email": self.barber ,  "otp_number": 999999,       "new_password": "12345678"})

            self.assertEqual(response.data["error"], "otp does not match")
            
       
    def test_otp_expires_after_10_minutes(self):
        url = reverse('confirm_reset')
                        #create a otp 
        otp=PasswordOTPReset.objects.create(
                            user= self.barber,
                            reset_number= 123456,
                        )
        PasswordOTPReset.objects.filter(pk=otp.pk).update(
        created_at=timezone.now() - timedelta(minutes=11)
    )
        
        response = self.client.post(url, {"email": self.barber ,  "otp_number": otp.reset_number,       "new_password": "12345678"})    

        self.assertEqual(response.data["error"], "time is already passed")

    def test_new_password_sets_and_otp_isused_become_true(self):
        url = reverse('confirm_reset')
        #create a otp 
        otp = PasswordOTPReset.objects.create(
            user= self.user,
            reset_number= 123456
        )
        response = self.client.post(url, {"email": self.user ,  "otp_number": otp.reset_number, "new_password": "12345678"})

        self.assertEqual(response.data["message"], "the email is successfully sent")
        otp.refresh_from_db()
        self.assertTrue(otp.is_used)

        url2 = reverse('token_obtain_pair')
        
        response2 = self.client.post(url2, {'email': self.user, 'password': '12345678'})

        self.assertEqual(response2.status_code, status.HTTP_200_OK)
        self.assertIn('access', response2.data)
        self.assertIn('refresh', response2.data)

    

