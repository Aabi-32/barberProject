from .models import Notification
import factory
from Auth.factories import UserFactory
from appointments.factories import AppointmentFactory


class NottificationFactory(factory.django.DjangoModelFactory):

    class Meta:
        model= Notification
    
    recipient = factory.SubFactory(UserFactory)
    title= factory.Faker('title')
    body = factory.Faker('sentence')
    is_read= False 

    class Params:
        appointment_type = factory.Trait(
            related_object= factory.SubFactory(AppointmentFactory)
        )
        # latter we will have the reviews part in here
