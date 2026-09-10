#create new otp database  
# the moedel should have some fields like otp number , and creted  also is used and lastly the user,
import random

from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import PasswordOTPReset
from .tasks import send_password_reset_code_mail , send_successful_password_reset_mail

User= get_user_model()

def request_password_reset(email):

    try:
        user= User.objects.get(email=email)
    except User.DoesNotExist as e:
        return True

    OTP_number = f"{random.randint(100000, 999999)}"

    PasswordOTPReset.objects.update_or_create(
        user=user,
        defaults={
            "reset_number": OTP_number,
            "created_at": timezone.now,
            "is_used": False
        }
        
    )

    send_password_reset_code_mail.delay(
        recipient_email= user.email,
        otp_number= OTP_number,
        first_name= user.first_name
    )

    return True



def confirm_password_reset(email , OTP , new_password):

    try:
        user= User.objects.get(email=email)
    except User.DoesNotExist as e:
        return False , "user not found"

    try:
        user_otp = PasswordOTPReset.objects.get(user=user , is_used=False)
    except PasswordOTPReset.DoesNotExist:
        return False , "the otp is not valid"
    
    if user_otp.reset_number != OTP :
        return False , "otp does not match"

    time_limit = user_otp.created_at + timezone.timedelta(minutes=10)

    if timezone.now() > time_limit:
        return False , "time is already passed"


    user.set_password(new_password)
    user.save()

    user_otp.is_used=True
    user_otp.save()

    send_successful_password_reset_mail.delay(
        recipient_email = user.email,
        first_name = user.first_name
    )

    return True , "the email is successfully sent"

    