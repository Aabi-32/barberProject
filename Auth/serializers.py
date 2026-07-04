from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            'id', 'clerk_id', 'email', 'first_name', 'last_name',
            'phone_number', 'role', 'profile_photo_url', 'is_active',
        ]
        read_only_fields = fields
