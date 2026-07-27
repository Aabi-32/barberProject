from rest_framework import serializers

from .models import Reviews


class ReviewSerializer(serializers.ModelSerializer):
    barber_name = serializers.SerializerMethodField()
    customer_name = serializers.SerializerMethodField()

    class Meta:
        model = Reviews
        fields = ['id', 'appointment', 'rating', 'comments', 'barber_name', 'customer_name', 'created_at']
        read_only_fields = ['id', 'barber_name', 'customer_name', 'created_at']

    def get_barber_name(self, obj) -> str:
        return str(obj.barber)

    def get_customer_name(self, obj) -> str:
        return str(obj.customer)
