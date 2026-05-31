from django.db import transaction
from django.contrib.auth import get_user_model
from rest_framework.exceptions import ValidationError
from authentication.models import CustomerProfile

User = get_user_model()

class UserRegistrationService:
    @staticmethod
    @transaction.atomic
    def register_customer(phone, password, full_name, notes=None, default_location=""):
        if User.objects.filter(phone=phone).exists():
            raise ValidationError({'phone': 'A user with this phone number already exists.'})
        
        # Create user as CUSTOMER
        user = User.objects.create_user(
            phone=phone,
            password=password,
            role='CUSTOMER'
        )
        
        # Create Customer profile
        CustomerProfile.objects.create(
            user=user,
            full_name=full_name,
            notes=notes,
            default_location=default_location
        )
        return user


class FCMTokenService:
    @staticmethod
    def update_fcm_token(user, fcm_token):
        user.fcm_token = fcm_token
        user.save(update_fields=['fcm_token'])
        return user
