from celery import shared_task
from django.contrib.auth import get_user_model
import logging
from notifications.services import notificationService
from .models import Reviews

logger = logging.getLogger(__name__)


User = get_user_model()
@shared_task(name="send_reviews_task_push", max_retries=3, default_retry_delay=60)
def send_reviews_task_push(user_id, title , body , related_object_id):

    related_object= Reviews.objects.get(id=related_object_id)

    try:
        user = User.objects.get(barber_profile__barber_id=user_id)

    except User.DoesNotExist:
        logger.exception('reviews nottification can not be send')

    try:
        notificationService.send_push(
                user= user,
                title=title, 
                body= body,
                related_object=related_object
                    )
    except Exception as e:
           logger.exception('push_nottificaton for reviews is failed')

    

        


    