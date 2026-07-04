import datetime

from django.core.management.base import BaseCommand
from django.utils import timezone

from Auth.models import BarberProfile
from appointments.models import Timeslots, WorkingHours


class Command(BaseCommand):
    help = (
        "Generate Timeslots rows from each barber's WorkingHours for a rolling "
        "window of upcoming days. Safe to re-run (idempotent). Intended to be "
        "invoked on a recurring schedule (cron / Celery beat / Task Scheduler)."
    )

    def add_arguments(self, parser):
        parser.add_argument('--days-ahead', type=int, default=14)

    def handle(self, *args, **options):
        days_ahead = options['days_ahead']
        now = timezone.now()
        today = timezone.localdate()
        created_count = 0
        for profile in BarberProfile.objects.select_related('barber'):
            barber = profile.barber
            working_hours_by_day = {wh.day_of_week: wh for wh in WorkingHours.objects.filter(barber=barber)}
            if not working_hours_by_day:
                continue

            duration = datetime.timedelta(minutes=profile.slot_duration_minutes)

            for offset in range(days_ahead + 1):
                day = today + datetime.timedelta(days=offset)
                wh = working_hours_by_day.get(day.weekday())
                if wh is None or wh.is_day_off:
                    continue

                slot_start = timezone.make_aware(datetime.datetime.combine(day, wh.start_time))
                day_end = timezone.make_aware(datetime.datetime.combine(day, wh.end_time))

                while slot_start + duration <= day_end:
                    if slot_start >= now:
                        _, created = Timeslots.objects.get_or_create(
                            barber=barber,
                            date=day,
                            start_datetime=slot_start,
                            defaults={'end_datetime': slot_start + duration, 'working_hours': wh},
                        )
                        if created:
                            created_count += 1
                    slot_start += duration

        self.stdout.write(self.style.SUCCESS(f'Created {created_count} timeslot(s).'))
