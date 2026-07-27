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
    """Sends a transactional email through the configured SMTP backend.

    Runs on a Celery worker in production (see CELERY_TASK_ALWAYS_EAGER in
    settings.py) so a slow/unreachable SMTP server never blocks an API
    request. Retries a few times on transient failures before giving up.
    """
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
    except Exception as exc:
        logger.warning('send_email_task failed for %s: %s', recipient_list, exc)
        raise self.retry(exc=exc)
