from rest_framework import serializers

from .models import Appointments, Timeslots, WorkingHours


class appointmentSerializer(serializers.ModelSerializer):

    class Meta:
        model = Appointments
        fields = ['id', 'barber', 'customer', 'timeslot', 'status', 'created_at', 'updated_at']
        read_only_fields = ['id', 'status', 'created_at', 'updated_at']


class timeslottSerializer(serializers.ModelSerializer):

    class Meta:
        model = Timeslots
        fields = ['id', 'barber', 'working_hours', 'date', 'start_datetime', 'end_datetime', 'is_booked']
        read_only_fields = ['id', 'barber', 'working_hours', 'is_booked']


class WorkingHourSerializer(serializers.ModelSerializer):

    class Meta:
        model = WorkingHours
        fields = ['id', 'day_of_week', 'start_time', 'end_time', 'is_day_off']
        read_only_fields = ['id']

    def validate(self, attrs):
        # For partial updates some fields may be absent — fall back to the saved instance.
        is_day_off = attrs.get('is_day_off', getattr(self.instance, 'is_day_off', False))
        if not is_day_off:
            start = attrs.get('start_time', getattr(self.instance, 'start_time', None))
            end = attrs.get('end_time', getattr(self.instance, 'end_time', None))
            if start and end and start >= end:
                raise serializers.ValidationError(
                    {"end_time": "End time must be after start time."}
                )
        return attrs
