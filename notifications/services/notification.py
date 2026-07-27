import logging

from django.contrib.contenttypes.models import ContentType

from Auth.models import DeviceToken
from ..models import Notification

logger = logging.getLogger(__name__)

_firebase_initialized = False


def _init_firebase():
    global _firebase_initialized
    if _firebase_initialized:
        return
    import firebase_admin
    from firebase_admin import credentials
    from django.conf import settings
    if not firebase_admin._apps:
        cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
        firebase_admin.initialize_app(cred)
    _firebase_initialized = True


class notificationService:

    @staticmethod
    def send_push(user, title, body, related_object=None, data=None):
        

      
        notification_kwargs = {'recipient': user, 'title': title, 'body': body}
        if related_object is not None:
            notification_kwargs['related_object_type'] = ContentType.objects.get_for_model(related_object)
            notification_kwargs['related_object_id'] = str(related_object.pk)
        Notification.objects.create(**notification_kwargs)

        try:
            device = DeviceToken.objects.get(user=user)
        except DeviceToken.DoesNotExist:
            return

        try:
            _init_firebase()
            from firebase_admin import messaging
            message = messaging.Message(
                notification=messaging.Notification(title=title, body=body),
                token=device.token,
                data={k: str(v) for k, v in (data or {}).items()},
            )
            messaging.send(message)
        except Exception as exc:
            logger.warning("FCM push failed for user %s: %s", user.pk, exc)

    @staticmethod
    def send_email(user, subject, message):
        """Queues a transactional email for `user` via Celery (notifications.tasks.send_email_task).

        Best-effort: a user with no email on file, or a broker that's
        unreachable, is logged and swallowed rather than raised — email
        delivery must never break the request/response cycle it was
        triggered from (mirrors send_push's error handling below).
        """
        if not getattr(user, 'email', None):
            return

        from ..tasks import send_email_task
        try:
            send_email_task.delay(subject, message, [user.email])
        except Exception as exc:
            logger.warning('Could not queue email for user %s: %s', user.pk, exc)

    @staticmethod
    def get_user_notifications(user):
        return Notification.objects.filter(recipient=user)

    @staticmethod
    def mark_as_read(notification_id, user):
        """Returns 1 if updated, 0 if not found."""
        return Notification.objects.filter(id=notification_id, recipient=user).update(is_read=True)

    @staticmethod
    def mark_all_read(user):
        return Notification.objects.filter(recipient=user, is_read=False).update(is_read=True)

    @staticmethod
    def register_device(user, token, device_type):
        device, _ = DeviceToken.objects.update_or_create(
            user=user,
            defaults={'token': token, 'device_type': device_type},
        )
        return device

    @staticmethod
    def unregister_device(user):
        DeviceToken.objects.filter(user=user).delete()
