from rest_framework import serializers
from habits.models import Habit


class HabitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Habit
        fields = ["id", "user", "created", "updated", "title", "description", "icon"]
        read_only_fields = ["id", "user", "created", "updated"]
