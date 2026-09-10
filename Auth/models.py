from django.db import models
import uuid
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)  # Hashes the password
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):

    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('barber', 'Barber'),
        ('customer', 'Customer'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    first_name = models.CharField(max_length=50, blank=True, null=True)
    last_name = models.CharField(max_length=50, blank=True, null=True)
    email = models.EmailField(max_length=254, unique=True, blank=True, null=True)
    role = models.CharField(choices=ROLE_CHOICES, max_length=25, default='customer', db_index=True)
    phone_number = models.CharField(max_length=30, blank=True, null=True)
    profile_photo_url = models.URLField(max_length=500, blank=True, null=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    #REQUIRED_FIELDS = []

    def __str__(self):
        return self.email or str(self.id)


class BarberProfile(models.Model):

    STATUS_CHOICES = (
        ('available', 'Available'),
        ('busy', 'With a Client'),
        ('break', 'On Break'),
        ('off', 'Off Duty'),
    )

    barber = models.OneToOneField(User, on_delete=models.CASCADE, related_name='barber_profile')

    bio = models.CharField(max_length=250, blank=True, null=True)
    years_of_experience = models.PositiveIntegerField(default=0)
    slot_duration_minutes = models.PositiveIntegerField(default=30)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available', db_index=True)
    last_updated = models.DateTimeField(auto_now=True)


class DeviceToken(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='Device_token')
    token = models.CharField(max_length=50)
    device_type = models.CharField(max_length=10)
    last_seen = models.DateTimeField(auto_now=True)

class PasswordOTPReset(models.Model):
    user=models.ForeignKey(User, on_delete=models.CASCADE , related_name='user_otp' )
    reset_number= models.CharField(blank=False , max_length=6)

    created_at= models.DateTimeField(auto_now_add=True)
    is_used= models.BooleanField(default=False)