from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Habit(models.Model):
    user = models.ForeignKey(
        "auth.User", on_delete=models.CASCADE, related_name="habits"
    )
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    title = models.CharField(max_length=20, blank=False)
    description = models.CharField(max_length=100, blank=True, default="")
    icon = models.CharField(max_length=20)

    class Meta:
        ordering = ["created"]


class Record(models.Model):
    habit = models.ForeignKey(Habit, on_delete=models.CASCADE, related_name="records")
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    content = models.TextField(blank=False)
    recorded = models.DateField(blank=False)
    level = models.IntegerField(
        default=3, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )

    class Meta:
        ordering = ["created"]


class Template(models.Model):
    habit = models.ForeignKey(Habit, on_delete=models.CASCADE, related_name="templates")
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    content = models.TextField(blank=False)

    class Meta:
        ordering = ["created"]
