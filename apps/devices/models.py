from django.db import models


class Device(models.Model):
    user = models.ForeignKey(
        'users.PlatformUser',
        on_delete=models.CASCADE,
        related_name='devices',
    )
    name = models.CharField(max_length=100)
    ip_address = models.GenericIPAddressField()
    is_active = models.BooleanField(default=True)
    last_seen = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'name')

    def __str__(self):
        return f"{self.name} ({self.ip_address}) — {self.user}"
