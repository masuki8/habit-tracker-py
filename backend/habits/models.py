from django.db import models
from django.contrib.auth.models import User

ICON_CHOICES = [
]


class Habit(models.Model):
    user = models.ForeignKey("auth.User", on_delete=models.CASCADE, related_name="habits")
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    title = models.CharField(max_length=20, blank=False)
    description = models.CharField(max_length=100, blank=True, default=None)
    icon = models.CharField(choices=ICON_CHOICES, default=None, max_length=20)

    class Meta:
        ordering = ["created"]
