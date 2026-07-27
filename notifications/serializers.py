from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['id', 'recipient', 'title', 'body', 'is_read', 'created_at']
        read_only_fields = ['id',   'title', 'body', 'created_at']


class DeviceTokenSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=4096)
    device_type = serializers.ChoiceField(choices=['ios', 'android'])
