from rest_framework import serializers
from orders.models import Order
from orders.services import OrderCreationService
from authentication.serializers import CustomerProfileSerializer, UserSerializer

class OrderCustomerSerializer(serializers.Serializer):
    phone = serializers.CharField(source='user.phone')
    full_name = serializers.CharField()
    notes = serializers.CharField()
    default_location = serializers.CharField()


class OrderDriverSerializer(serializers.Serializer):
    phone = serializers.CharField(source='user.phone')
    vehicle_info = serializers.CharField()
    is_available = serializers.BooleanField()


class OrderSerializer(serializers.ModelSerializer):
    customer = OrderCustomerSerializer(read_only=True)
    driver = OrderDriverSerializer(read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 
            'customer', 
            'driver', 
            'quantity', 
            'location', 
            'status', 
            'created_at', 
            'updated_at'
        ]


class OrderCreateSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    quantity = serializers.IntegerField()
    location = serializers.CharField(max_length=255)

    def create(self, validated_data):
        request = self.context.get('request')
        if not request or not request.user:
            raise serializers.ValidationError("Authentication context missing.")
            
        return OrderCreationService.create_order(
            customer_user=request.user,
            quantity=validated_data['quantity'],
            location=validated_data['location']
        )
