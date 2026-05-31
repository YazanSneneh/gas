from rest_framework import status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import CreateAPIView, ListAPIView
from orders.models import Order
from orders.serializers import OrderSerializer, OrderCreateSerializer
from orders.services import OrderAssignmentService, OrderDeliveryService
from authentication.models import DriverProfile

# Custom Permissions for Role-Based Access Control
class IsCustomer(permissions.BasePermission):
    def has_permission(self, request, view):
        return (
            request.user 
            and request.user.is_authenticated 
            and request.user.role == 'CUSTOMER'
        )


class IsDriver(permissions.BasePermission):
    def has_permission(self, request, view):
        return (
            request.user 
            and request.user.is_authenticated 
            and request.user.role == 'DRIVER'
        )


# Customer View Controllers
class OrderCreateView(CreateAPIView):
    permission_classes = [IsCustomer]
    serializer_class = OrderCreateSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context.update({"request": self.request})
        return context


class MyOrdersListView(ListAPIView):
    permission_classes = [IsCustomer]
    serializer_class = OrderSerializer

    def get_queryset(self):
        return Order.objects.filter(customer__user=self.request.user).order_by('-created_at')


# Driver View Controllers
class DriverOrdersDashboardView(APIView):
    permission_classes = [IsDriver]

    def get(self, request):
        try:
            driver_profile = request.user.driver_profile
        except DriverProfile.DoesNotExist:
            return Response(
                {"detail": "Driver profile not found."}, 
                status=status.HTTP_400_BAD_REQUEST
            )
            
        available_orders = Order.objects.filter(status='NEW').order_by('-created_at')
        active_order = Order.objects.filter(driver=driver_profile, status='ACCEPTED').first()
        
        return Response({
            "available_orders": OrderSerializer(available_orders, many=True).data,
            "active_order": OrderSerializer(active_order).data if active_order else None
        }, status=status.HTTP_200_OK)


class OrderAcceptView(APIView):
    permission_classes = [IsDriver]

    def post(self, request, pk):
        order = OrderAssignmentService.accept_order(request.user, pk)
        return Response(OrderSerializer(order).data, status=status.HTTP_200_OK)


class OrderDeliverView(APIView):
    permission_classes = [IsDriver]

    def post(self, request, pk):
        order = OrderDeliveryService.deliver_order(request.user, pk)
        return Response(OrderSerializer(order).data, status=status.HTTP_200_OK)
