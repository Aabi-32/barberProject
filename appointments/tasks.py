import logging

from celery import shared_task
from django.core.management import call_command

logger = logging.getLogger(__name__)


@shared_task(name='appointments.tasks.generate_timeslots_task')
def generate_timeslots_task(days_ahead=14):
    """Celery-beat entry point for the `generate_timeslots` management command.

    Regenerates the rolling window of upcoming Timeslots from each barber's
    WorkingHours. Idempotent — safe to run nightly (see Brbproject/celery.py
    beat_schedule) or trigger manually via `generate_timeslots_task.delay()`.
    """
    try:
        call_command('generate_timeslots', days_ahead=days_ahead)
    except Exception:
        logger.exception('generate_timeslots_task failed')
        raise
