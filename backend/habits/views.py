from datetime import timedelta

from django.db.models import Prefetch
from django.utils import timezone
from django.utils.functional import cached_property
from rest_framework.exceptions import ValidationError
from habits.models import Habit, Record
from habits.serializers import HabitReadSerializer, HabitSerializer, RecordSerializer
from habits.permissions import IsOwner, IsRecordOwner
from rest_framework import permissions
from rest_framework import viewsets


class HabitViewSet(viewsets.ModelViewSet):
    """
    This ViewSet automatically provides `list`, `create`, `retrieve`,
    `update` and `destroy` actions.
    """

    queryset = Habit.objects.all()
    serializer_class = HabitSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    @cached_property
    def record_days(self):
        try:
            days = int(self.request.query_params.get("days", "0"))
        except (TypeError, ValueError):
            raise ValidationError({"days": "0から365の整数を指定してください。"})
        if not 0 <= days <= 365:
            raise ValidationError({"days": "0から365の整数を指定してください。"})
        return days

    def get_serializer_class(self):
        if self.action in ("list", "retrieve") and self.record_days > 0:
            return HabitReadSerializer
        return HabitSerializer

    def get_queryset(self):
        queryset = Habit.objects.filter(user=self.request.user)
        if self.action in ("list", "retrieve") and self.record_days > 0:
            today = timezone.localdate()
            records = Record.objects.filter(
                recorded__range=(today - timedelta(days=self.record_days - 1), today)
            ).order_by("recorded", "pk")
            queryset = queryset.prefetch_related(
                Prefetch("records", queryset=records, to_attr="heatmap_records")
            )
        return queryset

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class RecordViewSet(viewsets.ModelViewSet):
    """
    This ViewSet automatically provides `list`, `create`, `retrieve`,
    `update` and `destroy` actions.
    """

    queryset = Record.objects.all()
    serializer_class = RecordSerializer
    permission_classes = [permissions.IsAuthenticated, IsRecordOwner]

    def get_queryset(self):
        queryset = Record.objects.filter(habit__user=self.request.user).select_related(
            "habit"
        )
        habit_id = self.request.query_params.get("habit_id")
        if habit_id is not None:
            userHabitIds = Habit.objects.filter(user=self.request.user).values_list(
                "id", flat=True
            )
            if habit_id not in userHabitIds:
                raise ValidationError(
                    "You do not have permission to access this habit's records."
                )
            queryset = queryset.filter(habit_id=habit_id)
        return queryset
