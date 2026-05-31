from django.contrib import admin, messages
from django.db import transaction
from orders.models import Order
from authentication.models import DriverProfile

@admin.action(description="Force reset driver assignment")
def force_reset_driver_assignment(modeladmin, request, queryset):
    orders_to_reset = queryset.filter(status='ACCEPTED')
    count = 0
    with transaction.atomic():
        for order in orders_to_reset:
            driver = order.driver
            if driver:
                driver.is_available = True
                driver.save(update_fields=['is_available'])
            
            order.driver = None
            order.status = 'NEW'
            order.save(update_fields=['driver', 'status', 'updated_at'])
            count += 1
            
    if count > 0:
        modeladmin.message_user(
            request, 
            f"Successfully reset assignment for {count} order(s). Drivers have been marked as available again.", 
            messages.SUCCESS
        )
    else:
        modeladmin.message_user(
            request, 
            "No accepted orders were found in the selection. Only orders in 'Accepted' status can be reset.", 
            messages.WARNING
        )


class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer_link', 'driver_link', 'quantity', 'location', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = (
        'id',
        'location',
        'customer__full_name',
        'customer__user__phone',
        'driver__user__phone'
    )
    readonly_fields = ('created_at', 'updated_at')
    actions = [force_reset_driver_assignment]

    def customer_link(self, obj):
        return f"{obj.customer.full_name} ({obj.customer.user.phone})"
    customer_link.short_description = 'Customer'

    def driver_link(self, obj):
        if obj.driver:
            return f"{obj.driver.user.phone} ({obj.driver.vehicle_info})"
        return "-"
    driver_link.short_description = 'Driver'

admin.site.register(Order, OrderAdmin)
