from django.db import models


class Notification(models.Model):
    class Event(models.TextChoices):
        USER_REGISTERED = 'user_registered', 'Usuario registrado'

    class Channel(models.TextChoices):
        LOG = 'log', 'Log'
        EMAIL = 'email', 'Email'

    user = models.ForeignKey(
        'users.PlatformUser',
        on_delete=models.CASCADE,
        related_name='notifications',
    )
    event = models.CharField(max_length=50, choices=Event.choices)
    channel = models.CharField(max_length=50, choices=Channel.choices)
    payload = models.JSONField(default=dict)
    success = models.BooleanField(default=False)
    sent_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"[{self.channel}] {self.event} → {self.user} ({'ok' if self.success else 'fail'})"
