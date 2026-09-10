import logging

from celery import shared_task
from django.core.management import call_command
from django.contrib.auth import get_user_model

from notifications.services.notification import notificationService
from .models import Appointments

logger = logging.getLogger(__name__)

User = get_user_model()


@shared_task(name='appointments.tasks.generate_timeslots_task')
def generate_timeslots_task(days_ahead=14):
    
    try:
        call_command('generate_timeslots', days_ahead=days_ahead)
    except Exception:
        logger.exception('generate_timeslots_task failed')
        raise

@shared_task(name='appointments.tasks.send_push_task')
def send_push_task(user_id, title, body ,  related_object_id):
       
       user= User.objects.get(id=user_id)
       appointment = Appointments.objects.get(id=related_object_id)

       try:
        notificationService.send_push(
                user= user,
                title=title, 
                body= body,
                related_object=appointment
                    )
       except Exception as e:
           logger.exception('push_nottificaton for appointment is failed')
       

