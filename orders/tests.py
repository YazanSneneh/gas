from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from rest_framework.test import APITestCase
from rest_framework import status
from rest_framework.exceptions import ValidationError
from authentication.services import UserRegistrationService
from authentication.models import DriverProfile
from orders.models import Order
from orders.services import OrderCreationService, OrderAssignmentService, OrderDeliveryService

User = get_user_model()

class OrderServiceTests(TestCase):
    def setUp(self):
        # Create Customer
        self.customer_user = UserRegistrationService.register_customer(
            phone="0791111111",
            password="customerpass",
            full_name="John Doe",
            default_location="Amman"
        )
        
        # Create Drivers
        self.driver_user_1 = User.objects.create_user(phone="0792222222", password="driverpass", role="DRIVER")
        self.driver_profile_1 = DriverProfile.objects.create(user=self.driver_user_1, vehicle_info="Van 1", is_available=True)
        
        self.driver_user_2 = User.objects.create_user(phone="0793333333", password="driverpass", role="DRIVER")
        self.driver_profile_2 = DriverProfile.objects.create(user=self.driver_user_2, vehicle_info="Van 2", is_available=True)

    def test_order_creation_success(self):
        order = OrderCreationService.create_order(
            customer_user=self.customer_user,
            quantity=5,
            location="West Amman"
        )
        self.assertEqual(order.quantity, 5)
        self.assertEqual(order.location, "West Amman")
        self.assertEqual(order.status, "NEW")
        self.assertEqual(order.customer.user, self.customer_user)
        self.assertIsNone(order.driver)

    def test_order_creation_invalid_quantity(self):
        with self.assertRaises(ValidationError):
            OrderCreationService.create_order(self.customer_user, quantity=0, location="Amman")
            
        with self.assertRaises(ValidationError):
            OrderCreationService.create_order(self.customer_user, quantity=11, location="Amman")

    def test_order_creation_invalid_role(self):
        # A driver trying to create an order should fail
        with self.assertRaises(PermissionDenied):
            OrderCreationService.create_order(self.driver_user_1, quantity=3, location="Amman")

    def test_order_acceptance_success(self):
        order = OrderCreationService.create_order(self.customer_user, quantity=3, location="Amman")
        
        # Accept order
        accepted_order = OrderAssignmentService.accept_order(self.driver_user_1, order.id)
        self.assertEqual(accepted_order.status, "ACCEPTED")
        self.assertEqual(accepted_order.driver, self.driver_profile_1)
        
        # Driver should be marked unavailable
        self.driver_profile_1.refresh_from_db()
        self.assertFalse(self.driver_profile_1.is_available)

    def test_order_acceptance_already_accepted(self):
        order = OrderCreationService.create_order(self.customer_user, quantity=3, location="Amman")
        OrderAssignmentService.accept_order(self.driver_user_1, order.id)
        
        # Driver 2 trying to accept same order should fail
        with self.assertRaises(ValidationError):
            OrderAssignmentService.accept_order(self.driver_user_2, order.id)

    def test_order_acceptance_busy_driver(self):
        order1 = OrderCreationService.create_order(self.customer_user, quantity=3, location="Amman")
        order2 = OrderCreationService.create_order(self.customer_user, quantity=2, location="Zarqa")
        
        # Driver 1 accepts order 1 (is now busy)
        OrderAssignmentService.accept_order(self.driver_user_1, order1.id)
        
        # Driver 1 trying to accept order 2 should fail
        with self.assertRaises(ValidationError):
            OrderAssignmentService.accept_order(self.driver_user_1, order2.id)

    def test_order_delivery_success(self):
        order = OrderCreationService.create_order(self.customer_user, quantity=3, location="Amman")
        OrderAssignmentService.accept_order(self.driver_user_1, order.id)
        
        # Deliver order
        delivered_order = OrderDeliveryService.deliver_order(self.driver_user_1, order.id)
        self.assertEqual(delivered_order.status, "DELIVERED")
        
        # Driver should be marked available again
        self.driver_profile_1.refresh_from_db()
        self.assertTrue(self.driver_profile_1.is_available)

    def test_order_delivery_wrong_driver(self):
        order = OrderCreationService.create_order(self.customer_user, quantity=3, location="Amman")
        OrderAssignmentService.accept_order(self.driver_user_1, order.id)
        
        # Driver 2 trying to deliver Driver 1's order should fail
        with self.assertRaises(PermissionDenied):
            OrderDeliveryService.deliver_order(self.driver_user_2, order.id)


class OrderAPITests(APITestCase):
    def setUp(self):
        # Create Customer
        self.customer_user = UserRegistrationService.register_customer(
            phone="0791111111",
            password="customerpass",
            full_name="John Doe",
            default_location="Amman"
        )
        
        # Create Driver
        self.driver_user = User.objects.create_user(phone="0792222222", password="driverpass", role="DRIVER")
        self.driver_profile = DriverProfile.objects.create(user=self.driver_user, vehicle_info="Toyota Prius", is_available=True)

        # Login Customer
        login_res = self.client.post('/api/auth/customer/login/', {"phone": "0791111111", "password": "customerpass"})
        self.customer_token = login_res.data["access"]
        
        # Login Driver
        login_res_drv = self.client.post('/api/auth/driver/login/', {"phone": "0792222222", "password": "driverpass"})
        self.driver_token = login_res_drv.data["access"]

    def test_customer_order_flow_api(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.customer_token}')
        
        # Create order
        create_res = self.client.post('/api/orders/', {"quantity": 5, "location": "Swafieh"})
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        order_id = create_res.data["id"]
        
        # Check my orders list
        list_res = self.client.get('/api/orders/my/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 1)
        self.assertEqual(list_res.data[0]["id"], order_id)

    def test_driver_order_flow_api(self):
        # Customer creates an order
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.customer_token}')
        create_res = self.client.post('/api/orders/', {"quantity": 2, "location": "Khalda"})
        order_id = create_res.data["id"]
        
        # Driver views dashboard
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.driver_token}')
        dash_res = self.client.get('/api/driver/orders/')
        self.assertEqual(dash_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(dash_res.data["available_orders"]), 1)
        self.assertIsNone(dash_res.data["active_order"])
        
        # Driver accepts order
        accept_res = self.client.post(f'/api/orders/{order_id}/accept/')
        self.assertEqual(accept_res.status_code, status.HTTP_200_OK)
        self.assertEqual(accept_res.data["status"], "ACCEPTED")
        
        # Driver dashboard now shows active order and 0 available
        dash_res = self.client.get('/api/driver/orders/')
        self.assertEqual(len(dash_res.data["available_orders"]), 0)
        self.assertEqual(dash_res.data["active_order"]["id"], order_id)
        
        # Driver delivers order
        deliver_res = self.client.post(f'/api/orders/{order_id}/deliver/')
        self.assertEqual(deliver_res.status_code, status.HTTP_200_OK)
        self.assertEqual(deliver_res.data["status"], "DELIVERED")
        
        # Driver dashboard is clear again
        dash_res = self.client.get('/api/driver/orders/')
        self.assertIsNone(dash_res.data["active_order"])
