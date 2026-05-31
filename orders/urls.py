from django.urls import path
from orders.views import (
    OrderCreateView,
    MyOrdersListView,
    DriverOrdersDashboardView,
    OrderAcceptView,
    OrderDeliverView
)

urlpatterns = [
    path('orders/', OrderCreateView.as_view(), name='order_create'),
    path('orders/my/', MyOrdersListView.as_view(), name='my_orders'),
    path('driver/orders/', DriverOrdersDashboardView.as_view(), name='driver_dashboard'),
    path('orders/<int:pk>/accept/', OrderAcceptView.as_view(), name='order_accept'),
    path('orders/<int:pk>/deliver/', OrderDeliverView.as_view(), name='order_deliver'),
]
