from django.db import models
from authentication.models import CustomerProfile, DriverProfile

class Order(models.Model):
    STATUS_CHOICES = (
        ('NEW', 'New'),
        ('ACCEPTED', 'Accepted'),
        ('DELIVERED', 'Delivered'),
    )

    customer = models.ForeignKey(CustomerProfile, on_delete=models.CASCADE, related_name='orders')
    driver = models.ForeignKey(DriverProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='orders')
    quantity = models.PositiveIntegerField()
    location = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='NEW')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        driver_str = self.driver.user.phone if self.driver else "None"
        return f"Order #{self.id} - Customer: {self.customer.full_name} - Driver: {driver_str} ({self.status})"
