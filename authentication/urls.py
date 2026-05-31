from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from authentication.views import (
    CustomerSignupView,
    CustomerTokenObtainView,
    DriverTokenObtainView,
    FCMTokenUpdateView
)

urlpatterns = [
    path('customer/signup/', CustomerSignupView.as_view(), name='customer_signup'),
    path('customer/login/', CustomerTokenObtainView.as_view(), name='customer_login'),
    path('driver/login/', DriverTokenObtainView.as_view(), name='driver_login'),
    path('fcm-token/', FCMTokenUpdateView.as_view(), name='fcm_token_update'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]
