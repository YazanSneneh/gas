from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework.exceptions import AuthenticationFailed
from authentication.models import CustomerProfile, DriverProfile
from authentication.services import UserRegistrationService

User = get_user_model()

class CustomerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerProfile
        fields = ['full_name', 'notes', 'default_location']


class UserSerializer(serializers.ModelSerializer):
    customer_profile = CustomerProfileSerializer(read_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'phone', 'role', 'is_active', 'customer_profile']


class CustomerSignupSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)
    password = serializers.CharField(write_only=True, min_length=4)
    full_name = serializers.CharField(max_length=100)
    notes = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    default_location = serializers.CharField(max_length=255)

    def create(self, validated_data):
        return UserRegistrationService.register_customer(
            phone=validated_data['phone'],
            password=validated_data['password'],
            full_name=validated_data['full_name'],
            notes=validated_data.get('notes'),
            default_location=validated_data['default_location']
        )


class BaseRoleTokenObtainSerializer(TokenObtainPairSerializer):
    allowed_role = None

    def validate(self, attrs):
        # Base simplejwt validation (verifies phone and password credentials)
        data = super().validate(attrs)
        
        user = self.user
        
        # Check if user is active
        if not user.is_active:
            raise AuthenticationFailed('This account has been deactivated.', code='account_disabled')

        # Role validation
        if self.allowed_role and user.role != self.allowed_role:
            raise AuthenticationFailed(
                f'Access denied. Only users with the role {self.allowed_role} are allowed here.',
                code='invalid_role'
            )

        # Include basic user info in token response
        data['user'] = {
            'id': user.id,
            'phone': user.phone,
            'role': user.role
        }
        
        return data


class CustomerTokenObtainSerializer(BaseRoleTokenObtainSerializer):
    allowed_role = 'CUSTOMER'


class DriverTokenObtainSerializer(BaseRoleTokenObtainSerializer):
    allowed_role = 'DRIVER'


class FCMTokenSerializer(serializers.Serializer):
    fcm_token = serializers.CharField(max_length=255)
