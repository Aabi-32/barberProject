import logging

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


@shared_task(
        name='Auth.task.send_signup_welcome_email',
        bind=True,
        max_retries=3,
        default_retry_delay=60
)
def send_signup_welcome_email(self , subject , message , recipient_list ):

    if not recipient_list:
        return

    try:

        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=recipient_list,
            fail_silently=False,

        )

    except Exception as exc:  # noqa: BLE001
        logger.warning('send_email_task failed for %s: %s', recipient_list, exc)
        raise self.retry(exc=exc)


    

@shared_task(
        name='send_password_reset_code_mail',
        bind=True,
        max_retries=3,
        default_retry_delay=60     
)
def send_password_reset_code_mail( self , recipient_email , otp_number, first_name ):
    subject= "OTP to reset Password"
    message= f""" Hey { first_name} , here is your OTP to reset your password . please do not share to any one , the OTP will be available to use for about 10 minutes. {otp_number}"""

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list= [recipient_email], 
        fail_silently=False
    )

    

@shared_task(
        name='send_successful_password_reset_mail',
        bind=True,
        max_retries=3,
        default_retry_delay=60
)
def send_successful_password_reset_mail(self , recipient_email, first_name):
    subject= "Password Successfuly changed"
    message=f" Welcome Again {first_name}, your Password is changed and could be used. please ensure you keep your passwords strong."

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list= [recipient_email], 
        fail_silently=False
    )