from django.db import models


class Platform(models.Model):
    name = models.CharField(max_length=100, unique=True)
    config = models.JSONField(default=dict)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    def get_config(self, key, default=None):
        return self.config.get(key, default)
