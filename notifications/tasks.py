import logging

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


@shared_task(
    name='notifications.tasks.send_email_task',
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def send_email_task(self, subject, message, recipient_list):
   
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

"""
comming 
# appointments/tasks.py
from celery import shared_task
from .services import notificationService

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_email_task(self, recipient_email, subject, message):
    try:
        # Call the service layer (or send directly)
        # notificationService actually sends the SMTP email here
        notificationService.send_raw_email(recipient_email, subject, message)
    except Exception as exc:
        # Retry if the email server is temporarily down
        raise self.retry(exc=exc)

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_push_task(self, user_id, title, body, related_object_id):
    try:
        # Fetch user and send push notification
        notificationService.send_push_to_user(user_id, title, body, related_object_id)
    except Exception as exc:
        raise self.retry(exc=exc)

"""