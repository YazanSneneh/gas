from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from authentication.models import CustomerProfile, DriverProfile
from authentication.services import UserRegistrationService

User = get_user_model()

class AuthenticationServiceTests(TestCase):
    def test_register_customer_success(self):
        user = UserRegistrationService.register_customer(
            phone="1234567890",
            password="securepassword",
            full_name="John Doe",
            notes="Regular customer",
            default_location="Amman, Jordan"
        )
        self.assertEqual(user.phone, "1234567890")
        self.assertEqual(user.role, "CUSTOMER")
        self.assertTrue(user.check_password("securepassword"))
        
        profile = CustomerProfile.objects.get(user=user)
        self.assertEqual(profile.full_name, "John Doe")
        self.assertEqual(profile.notes, "Regular customer")
        self.assertEqual(profile.default_location, "Amman, Jordan")

    def test_register_customer_duplicate_phone(self):
        UserRegistrationService.register_customer(
            phone="1234567890",
            password="password1",
            full_name="John Doe",
            default_location="Location 1"
        )
        
        from rest_framework.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            UserRegistrationService.register_customer(
                phone="1234567890",
                password="password2",
                full_name="Jane Doe",
                default_location="Location 2"
            )


class AuthenticationAPITests(APITestCase):
    def setUp(self):
        # Create a Customer user
        self.customer_user = UserRegistrationService.register_customer(
            phone="0791111111",
            password="customerpass",
            full_name="Customer User",
            default_location="Amman"
        )
        # Create a Driver user (drivers are created by admin, so we use manager/admin method)
        self.driver_user = User.objects.create_user(
            phone="0792222222",
            password="driverpass",
            role="DRIVER"
        )
        self.driver_profile = DriverProfile.objects.create(
            user=self.driver_user,
            vehicle_info="Toyota Prius",
            is_available=True
        )

    def test_customer_signup_api(self):
        response = self.client.post('/api/auth/customer/signup/', {
            "phone": "0793333333",
            "password": "newpassword",
            "full_name": "New Customer",
            "notes": "Some notes",
            "default_location": "Zarqa"
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["phone"], "0793333333")
        self.assertEqual(response.data["role"], "CUSTOMER")

    def test_customer_login_success(self):
        response = self.client.post('/api/auth/customer/login/', {
            "phone": "0791111111",
            "password": "customerpass"
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertEqual(response.data["user"]["role"], "CUSTOMER")

    def test_customer_login_fails_for_driver(self):
        # A driver trying to log in through customer login endpoint should fail
        response = self.client.post('/api/auth/customer/login/', {
            "phone": "0792222222",
            "password": "driverpass"
        })
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_driver_login_success(self):
        response = self.client.post('/api/auth/driver/login/', {
            "phone": "0792222222",
            "password": "driverpass"
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertEqual(response.data["user"]["role"], "DRIVER")

    def test_driver_login_fails_for_customer(self):
        # A customer trying to log in through driver login endpoint should fail
        response = self.client.post('/api/auth/driver/login/', {
            "phone": "0791111111",
            "password": "customerpass"
        })
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_update_fcm_token_authenticated(self):
        # Login first to get JWT
        login_response = self.client.post('/api/auth/customer/login/', {
            "phone": "0791111111",
            "password": "customerpass"
        })
        token = login_response.data["access"]
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        response = self.client.post('/api/auth/fcm-token/', {
            "fcm_token": "new-fcm-push-token-12345"
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify database update
        self.customer_user.refresh_from_db()
        self.assertEqual(self.customer_user.fcm_token, "new-fcm-push-token-12345")
