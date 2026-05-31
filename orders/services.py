from django.db import transaction
from django.core.exceptions import PermissionDenied
from rest_framework.exceptions import ValidationError
from orders.models import Order
from django.shortcuts import get_object_or_404
from orders.notifications import NotificationService
from authentication.models import CustomerProfile, DriverProfile

class OrderCreationService:
    @staticmethod
    @transaction.atomic
    def create_order(customer_user, quantity, location):
        # Enforce customer role checks
        try:
            customer_profile = customer_user.customer_profile
        except CustomerProfile.DoesNotExist:
            raise PermissionDenied("Only customers can place orders.")
        
        # Enforce quantity constraints (1-10)
        if not (1 <= quantity <= 10):
            raise ValidationError({"quantity": "Order quantity must be between 1 and 10."})

        # Save order
        order = Order.objects.create(
            customer=customer_profile,
            quantity=quantity,
            location=location,
            status='NEW'
        )

        # Send push notification to available drivers
        NotificationService.notify_new_order_available(order)
        return order


class OrderAssignmentService:
    @staticmethod
    @transaction.atomic
    def accept_order(driver_user, order_id):
        # Enforce driver checks
        try:
            driver_profile = driver_user.driver_profile
        except DriverProfile.DoesNotExist:
            raise PermissionDenied("Only drivers can accept orders.")
        
        # Retrieve order
        order = get_object_or_404(Order, id=order_id)
        # try:
        #     order = Order.objects.select_for_update().get(id=order_id)
        # except Order.DoesNotExist:
        #     raise ValidationError({"order": "Order does not exist."})
        
        # Enforce rules
        if order.status != 'NEW':
            raise ValidationError({"order": "This order is no longer available to accept."})
            
        if order.driver is not None:
            raise ValidationError({"order": "This order has already been accepted by another driver."})
            
        if not driver_profile.is_available:
            raise ValidationError({"driver": "You are currently assigned to another active delivery."})
            
        # Update Order and Driver availability
        order.driver = driver_profile
        order.status = 'ACCEPTED'
        order.save(update_fields=['driver', 'status', 'updated_at'])
        
        driver_profile.is_available = False
        driver_profile.save(update_fields=['is_available'])
        
        # Notify Customer
        NotificationService.notify_order_accepted(order)
        return order


class OrderDeliveryService:
    @staticmethod
    @transaction.atomic
    def deliver_order(driver_user, order_id):
        # Enforce driver checks
        try:
            driver_profile = driver_user.driver_profile
        except DriverProfile.DoesNotExist:
            raise PermissionDenied("Only drivers can manage deliveries.")
            
        # Retrieve order
        try:
            order = Order.objects.select_for_update().get(id=order_id)
        except Order.DoesNotExist:
            raise ValidationError({"order": "Order does not exist."})
            
        # Enforce rules
        if order.status != 'ACCEPTED':
            raise ValidationError({"order": "Order is not in a state that can be marked delivered."})
            
        if order.driver != driver_profile:
            raise PermissionDenied("You are not the driver assigned to this order.")
            
        # Update Order status and Driver availability
        order.status = 'DELIVERED'
        order.save(update_fields=['status', 'updated_at'])
        
        driver_profile.is_available = True
        driver_profile.save(update_fields=['is_available'])
        
        # Notify Customer
        NotificationService.notify_order_delivered(order)
        return order
