import factory

from .models import BarberProfile , DeviceToken
from django.contrib.auth import get_user_model


User = get_user_model()

class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    email= factory.Sequence(lambda n: f'user{n}@example.com')

    first_name= factory.Faker('first_name')
    last_name = factory.Faker('last_name')
    phone_number= factory.Faker('phone_number')

    role='customer'
    is_active=True

    @factory.post_generation
    def password(obj, create, extracted, **kwargs ):
     if extracted:
         obj.set_password(extracted)
     else:
         obj.set_unusable_password()    
     if create:
         obj.save(update_fields= ['password'])    



class BarberFactory(UserFactory):

    role = 'barber'

    profile = factory.RelatedFactory(
        'Auth.factories.BarberProfileFactory',
        factory_related_name='barber')

class BarberProfileFactory(factory.django.DjangoModelFactory):
    class Meta:
        model =  BarberProfile
    barber=factory.SubFactory(BarberFactory , profile= None)
    bio = factory.Faker('sentence')
    years_of_experience = factory.Faker('random_int', min=0, max=20)
    slot_duration_minutes = 30
    status = 'available'

class DeviceTokenFactory(factory.django.DjangoModelFactory):

    class Meta:
        model = DeviceToken

    user= factory.SubFactory(UserFactory)

    token= factory.Sequence(lambda n: f'fcm_token_{n}')
    device_type= 'android'