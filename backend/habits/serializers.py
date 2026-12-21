from rest_framework import serializers
from habits.models import Habit, Record, Template


class HabitSerializer(serializers.ModelSerializer):
    
    recordsCount = serializers.SerializerMethodField()

    def get_recordsCount(self, habit):
        count = getattr(habit, "recordsCount", None)
        if count is None:
            return habit.records.count()
        return count
    
    class Meta:
        model = Habit
        fields = ["id", "user", "created", "updated", "title", "description", "icon", "recordsCount"]
        read_only_fields = ["id", "user", "created", "updated"]


class HabitRelatedSerializer(serializers.ModelSerializer):
    """Restrict writable habit references to the authenticated user's habits."""

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        fields["habit"].queryset = (
            Habit.objects.filter(user=request.user)
            if request and request.user.is_authenticated
            else Habit.objects.none()
        )
        return fields


class RecordSerializer(HabitRelatedSerializer):
    class Meta:
        model = Record
        fields = ["id", "habit", "created", "updated", "content", "recorded", "level"]
        read_only_fields = ["id", "created", "updated"]


class TemplateSerializer(HabitRelatedSerializer):
    class Meta:
        model = Template
        fields = ["id", "habit", "created", "updated", "content"]
        read_only_fields = ["id", "created", "updated"]


class HeatMapRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = Record
        fields = ["recorded", "level"]
        read_only_fields = fields


class HabitReadSerializer(HabitSerializer):
    records = serializers.SerializerMethodField()

    class Meta(HabitSerializer.Meta):
        fields = HabitSerializer.Meta.fields + ["records"]

    def get_records(self, obj):
        levels_by_date = {}
        for record in obj.heatmap_records:
            date = record.recorded
            levels_by_date[date] = max(
                levels_by_date.get(date, record.level), record.level
            )

        records = [
            {"recorded": date, "level": level}
            for date, level in sorted(levels_by_date.items())
        ]

        return HeatMapRecordSerializer(records, many=True).data
