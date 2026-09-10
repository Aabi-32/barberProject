from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers


from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [  # noqa: RUF012
            'id', 'email', 'first_name', 'last_name',
            'phone_number', 'role', 'profile_photo_url', 'is_active',
        ]
        read_only_fields = fields


class RegisterSerializer(serializers.ModelSerializer):
    
    
    password = serializers.CharField(write_only=True, validators=[validate_password], style={'input_type': 'password'})

    class Meta:
        model = User
        fields = [ # noqa: RUF012
            'id', 'email', 'password', 'first_name', 'last_name', 'phone_number']
        read_only_fields = ['id']  # noqa: RUF012
        extra_kwargs = {# noqa: RUF012
            'email': {'required': True, 'allow_null': False, 'allow_blank': False},
        }

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User.objects.create_user(password=password, 
        role='customer', **validated_data)
        try:
            from .tasks import send_signup_welcome_email
            send_signup_welcome_email.delay(
                subject="Welcome to Brb",
                message=" Welcome to the best Barber in the Town, we can not wait to serve you in your convinient time, please contact our Office for further enquries" ,
                recipient_list=[user.email]
            )
        except Exception as e:
            print(str(e))    
        return user 


class MeSerializer(serializers.ModelSerializer):
   

    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'phone_number', 'role', 'profile_photo_url', 'is_active']  # noqa: RUF012
        read_only_fields = ['id', 'email', 'role', 'is_active']  # noqa: RUF012


class BarberDirectorySerializer(serializers.ModelSerializer):
    

    bio = serializers.CharField(source='barber_profile.bio', read_only=True, allow_null=True)
    years_of_experience = serializers.IntegerField(source='barber_profile.years_of_experience', read_only=True)
    availability_status = serializers.CharField(source='barber_profile.status', read_only=True)
    average_rating = serializers.FloatField(read_only=True, allow_null=True)
    review_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = User
        fields = [  # noqa: RUF012
            'id', 'first_name', 'last_name', 'profile_photo_url',
            'bio', 'years_of_experience', 'availability_status',
            'average_rating', 'review_count',
        ]
        read_only_fields = fields


class AdminUserSerializer(serializers.ModelSerializer):
    """User management for the admin dashboard. `role`/`is_active` are
    writable (promote to barber/admin, deactivate an account) — everything
    else stays read-only, same as UserSerializer."""

    class Meta:
        model = User
        fields = [  # noqa: RUF012
            'id', 'email', 'first_name', 'last_name',
            'phone_number', 'role', 'profile_photo_url', 'is_active',
        ]
        read_only_fields = ['id', 'email', 'first_name', 'last_name', 'phone_number', 'profile_photo_url']  # noqa: RUF012
