import logging

from celery import shared_task
from django.core.management import call_command

logger = logging.getLogger(__name__)


@shared_task(name='appointments.tasks.generate_timeslots_task')
def generate_timeslots_task(days_ahead=14):
    
    try:
        call_command('generate_timeslots', days_ahead=days_ahead)
    except Exception:
        logger.exception('generate_timeslots_task failed')
        raise
