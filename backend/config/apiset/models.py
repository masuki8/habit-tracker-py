from django.conf import settings
from django.db import models

class AccountProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="habit_profile"
    )
    account_id = models.CharField(max_length=30, unique=True)
