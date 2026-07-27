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

# Pull CELERY_* settings from Django settings.py (the "namespace" restricts it
# to keys prefixed with CELERY_).
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover a `tasks.py` module inside each installed app.
app.autodiscover_tasks()

app.conf.beat_schedule = {
    # Rolling window of upcoming Timeslots, generated from each barber's
    # WorkingHours. Safe to re-run (idempotent) — see
    # appointments/management/commands/generate_timeslots.py.
    'generate-timeslots-nightly': {
        'task': 'appointments.tasks.generate_timeslots_task',
        'schedule': crontab(hour=0, minute=30),
    },
}


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
