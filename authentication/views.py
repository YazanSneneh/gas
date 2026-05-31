from rest_framework import status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from authentication.serializers import (
    CustomerSignupSerializer,
    UserSerializer,
    CustomerTokenObtainSerializer,
    DriverTokenObtainSerializer,
    FCMTokenSerializer
)
from authentication.services import FCMTokenService

class CustomerSignupView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = CustomerSignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        user_data = UserSerializer(user).data
        return Response(user_data, status=status.HTTP_201_CREATED)


class CustomerTokenObtainView(TokenObtainPairView):
    serializer_class = CustomerTokenObtainSerializer


class DriverTokenObtainView(TokenObtainPairView):
    serializer_class = DriverTokenObtainSerializer


class FCMTokenUpdateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = FCMTokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        FCMTokenService.update_fcm_token(request.user, serializer.validated_data['fcm_token'])
        return Response({'message': 'FCM token updated successfully.'}, status=status.HTTP_200_OK)
