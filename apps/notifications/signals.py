from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.notifications.tasks import send_notification
from apps.users.models import PlatformUser


@receiver(post_save, sender=PlatformUser)
def on_user_registered(sender, instance, created, **kwargs):
    if not created:
        return

    send_notification.delay(
        user_id=instance.id,
        event='user_registered',
        channels=['log', 'email'],
        payload={'platform': instance.platform.name},
    )
