import os
import logging
from django.conf import settings

logger = logging.getLogger(__name__)

# Try to initialize Firebase Admin SDK
firebase_initialized = False
try:
    import firebase_admin
    from firebase_admin import credentials, messaging
    
    cred_path = os.path.join(settings.BASE_DIR, 'firebase_credentials.json')
    if os.path.exists(cred_path):
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)
        firebase_initialized = True
        logger.info("Firebase Admin SDK initialized successfully.")
    else:
        logger.warning("firebase_credentials.json not found in project root. NotificationService will run in emulation mode.")
except Exception as e:
    logger.error(f"Failed to initialize Firebase Admin SDK: {e}. Emulation mode will be used.")

class NotificationService:
    @staticmethod
    def send_push_notification(fcm_token, title, body, data=None):
        if not fcm_token:
            logger.info("FCM token is empty; skipping notification.")
            return False

        if firebase_initialized:
            try:
                message = messaging.Message(
                    notification=messaging.Notification(
                        title=title,
                        body=body,
                    ),
                    data=data or {},
                    token=fcm_token,
                )
                response = messaging.send(message)
                logger.info(f"FCM Notification sent. Message ID: {response}")
                return True
            except Exception as e:
                logger.error(f"FCM SDK error: {e}. Falling back to emulation log.")

        # Emulation mode / Console fallback
        print("\n" + "="*60)
        print("*** [PUSH NOTIFICATION EMULATION] ***")
        print(f"Device Token: {fcm_token}")
        print(f"Title:        {title}")
        print(f"Body:         {body}")
        print(f"Data Payload: {data}")
        print("="*60 + "\n")
        logger.info(f"Emulated notification printed to console: {title}")
        return True

    @classmethod
    def notify_new_order_available(cls, order):
        from authentication.models import DriverProfile
        available_drivers = DriverProfile.objects.filter(is_available=True).select_related('user')
        
        for driver in available_drivers:
            token = driver.user.fcm_token or f"mock_token_driver_{driver.user.phone}"
            cls.send_push_notification(
                fcm_token=token,
                title="New Order Available",
                body=f"Order #{order.id} for {order.quantity} cylinder(s) at {order.location} is ready to accept.",
                data={"order_id": str(order.id), "action": "NEW_ORDER"}
            )

    @classmethod
    def notify_order_accepted(cls, order):
        customer_user = order.customer.user
        token = customer_user.fcm_token or f"mock_token_customer_{customer_user.phone}"
        cls.send_push_notification(
            fcm_token=token,
            title="Order Accepted",
            body=f"Your order #{order.id} has been accepted by driver {order.driver.user.phone}.",
            data={"order_id": str(order.id), "action": "ORDER_ACCEPTED"}
        )

    @classmethod
    def notify_order_delivered(cls, order):
        customer_user = order.customer.user
        token = customer_user.fcm_token or f"mock_token_customer_{customer_user.phone}"
        cls.send_push_notification(
            fcm_token=token,
            title="Order Delivered",
            body=f"Your order #{order.id} has been delivered successfully. Thank you!",
            data={"order_id": str(order.id), "action": "ORDER_DELIVERED"}
        )
