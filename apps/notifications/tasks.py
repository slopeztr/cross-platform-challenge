from celery import shared_task
from apps.notifications.handlers import get_handler
from apps.notifications.models import Notification
from apps.users.models import PlatformUser


@shared_task
def send_notification(user_id: int, event: str, channels: list, payload: dict):
    try:
        user = PlatformUser.objects.select_related('platform').get(id=user_id)
    except PlatformUser.DoesNotExist:
        return

    for channel in channels:
        try:
            handler = get_handler(channel)
            success = handler.send(user, event, payload)
        except Exception:
            success = False

        Notification.objects.create(
            user=user,
            event=event,
            channel=channel,
            payload=payload,
            success=success,
        )
