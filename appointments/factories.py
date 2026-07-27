import factory
from .models import Appointments , WorkingHours , Timeslots
from Auth.factories import UserFactory , BarberFactory
from datetime import time , timedelta , datetime
from django.utils import timezone 






class WorkingHoursFactory(factory.django.DjangoModelFactory):

    class Meta:
        model = WorkingHours   
        django_get_or_create=('barber', 'day_of_week')

    barber = factory.SubFactory(BarberFactory)
    day_of_week = 0
    start_time = time(9,0)
    end_time = time(17,0)
    is_day_off = False
    
class TimeslotsFactory(factory.django.DjangoModelFactory):

    class Meta:
        model= Timeslots
    barber = factory.SubFactory(BarberFactory)
    working_hours = factory.SubFactory(WorkingHoursFactory , barber = factory.SelfAttribute('..barber'))  
    date= factory.LazyFunction(timezone.localdate)
    start_datetime= factory.Sequence(lambda n: timezone.make_aware(datetime.combine(timezone.localdate(), time(9,0))) + timedelta(hours=n))
    end_datetime = factory.LazyAttribute(lambda o: o.start_datetime + timedelta(hours=1))
    is_booked = False


class AppointmentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model= Appointments
    class Params:
        completed = factory.Trait(status='completed')
        cancelled = factory.Trait(status='cancelled')   

  
    barber = factory.SubFactory(BarberFactory)
    customer = factory.SubFactory(UserFactory)
    status='pending'
    timeslot = factory.SubFactory(TimeslotsFactory, barber=factory.SelfAttribute('..barber'))


