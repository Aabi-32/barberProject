"""Celery application for Brbproject.

Handles everything that shouldn't block a request/response cycle: SMTP email
delivery (see notifications/tasks.py) and recurring background jobs (Celery
beat schedule below). In dev/test, CELERY_TASK_ALWAYS_EAGER (settings.py,
tied to DEBUG) makes `.delay()` run inline with no broker required; in Docker,
a real worker + Redis broker process these asynchronously.
"""
import os

from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Brbproject.settings')

app = Celery('Brbproject')


app.config_from_object('django.conf:settings', namespace='CELERY')


app.autodiscover_tasks()

app.conf.beat_schedule = {
    
    'generate-timeslots-nightly': {
        'task': 'appointments.tasks.generate_timeslots_task',
        'schedule': crontab(hour=0, minute=30),
    },

}


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
