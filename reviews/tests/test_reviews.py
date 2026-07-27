from django.test import TestCase

from ..models import Reviews
from django.contrib.auth import get_user_model
from appointments.models import Timeslots, WorkingHours
from appointments.services import appointmentService 
from datetime import datetime , date , time
from django.utils import timezone

User = get_user_model()

def make_timeslots(barber , working_hours , start_time=time(10,0), end_time=time(11,0) ,on_date=None):
    
    on_date = on_date or timezone.localdate()
    return Timeslots.objects.create(
        barber=barber,
        working_hours=working_hours,
        date=on_date,
        start_datetime=timezone.make_aware(datetime.combine(on_date, start_time)),
        end_datetime=timezone.make_aware(datetime.combine(on_date, end_time)),
    )

class ReviewTests(TestCase):

    def setUp(self):
        
        self.customer = User.objects.create_user(
            email='customer@example.com',
            password='password123', role='customer', first_name='John', last_name='Doe',
        )
        self.barber = User.objects.create_user(
            email='barber@example.com',
            password='password123', role='barber', first_name='Jane', last_name='Smith',
        )
        self.working_hours = WorkingHours.objects.create(
            barber=self.barber, day_of_week=0, start_time='09:00:00', end_time='17:00:00',
        )
        self.timeslot = make_timeslots(self.barber, self.working_hours)

