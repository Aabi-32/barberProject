from datetime import datetime, timedelta

from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from django.utils import timezone

from ..models import Timeslots, WorkingHours

# How many days ahead to generate timeslots when working hours are saved.
SLOT_GENERATION_DAYS_AHEAD = 14


class workingHoursService:

    @staticmethod
    def get_barber_working_hours(barber):
        return WorkingHours.objects.filter(barber=barber).order_by('day_of_week')

    @staticmethod
    @transaction.atomic
    def sync_timeslots(barber, working_hour):
        """Regenerate future timeslots whenever working hours are created or updated.

        Always deletes future unbooked slots for this working-hours row first, then
        recreates them based on the updated schedule. Already-booked slots are left
        untouched so existing customer appointments are not disrupted.

        If the day is marked as a day-off, only deletion happens — no new slots."""
        today = timezone.localdate()

        try:
            slot_duration = barber.barber_profile.slot_duration_minutes
        except ObjectDoesNotExist:
            slot_duration = 30

        # Remove future unbooked slots tied to this specific working-hours row.
        # is_booked=True slots are kept — they either have a customer booking or
        # were manually blocked by the barber.
        Timeslots.objects.filter(
            barber=barber,
            working_hours=working_hour,
            date__gte=today,
            is_booked=False,
        ).delete()

        if working_hour.is_day_off:
            return []

        tz_info = timezone.get_current_timezone()
        delta = timedelta(minutes=slot_duration)
        all_created = []

        for day_offset in range(SLOT_GENERATION_DAYS_AHEAD):
            date = today + timedelta(days=day_offset)
            if date.weekday() != working_hour.day_of_week:
                continue

            start_dt = datetime.combine(date, working_hour.start_time, tzinfo=tz_info)
            end_dt = datetime.combine(date, working_hour.end_time, tzinfo=tz_info)

            slots = []
            current = start_dt
            while current + delta <= end_dt:
                slots.append(Timeslots(
                    barber=barber,
                    working_hours=working_hour,
                    date=date,
                    start_datetime=current,
                    end_datetime=current + delta,
                ))
                current += delta

            # ignore_conflicts skips any slot that already exists (unique on barber+start_datetime)
            Timeslots.objects.bulk_create(slots, ignore_conflicts=True)
            all_created.extend(slots)

        return all_created
