from datetime import timedelta

from django.db.models import Count, Max, Prefetch
from django.utils import timezone
from django.utils.functional import cached_property
from rest_framework import permissions, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from habits.models import Habit, Record, Template
from habits.serializers import (
    HabitReadSerializer,
    HabitSerializer,
    HeatMapRecordSerializer,
    RecordSerializer,
    TemplateSerializer,
)
from habits.permissions import IsOwner, IsRecordTemplateOwner


class HabitViewSet(viewsets.ModelViewSet):
    """Manage the authenticated user's habits and optional heatmap records."""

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

    @property
    def include_records(self):
        return self.action in ("list", "retrieve") and self.record_days > 0

    def get_serializer_class(self):
        if self.include_records:
            return HabitReadSerializer
        return HabitSerializer

    def get_queryset(self):
        queryset = Habit.objects.filter(user=self.request.user).annotate(
            recordsCount=Count("records"),
        ).order_by("created", "pk")
        if self.include_records:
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

    @action(detail=True, methods=["get"], url_path=r"month/(?P<month>[0-9]{4}-[0-9]{2})")
    def month(self, request, pk=None, month=None):
        habit = self.get_object()
        period = serializers.DateField().run_validation(f"{month}-01")
        records = (
            habit.records.filter(recorded__year=period.year, recorded__month=period.month)
            .values("recorded")
            .annotate(level=Max("level"))
            .order_by("recorded")
        )
        return Response({"month": month, "records": HeatMapRecordSerializer(records, many=True).data})


class HabitRelatedViewSet(viewsets.ModelViewSet):
    """Scope habit-related resources to their owner and optional habit filter."""

    permission_classes = [permissions.IsAuthenticated, IsRecordTemplateOwner]

    def get_queryset(self):
        queryset = super().get_queryset().filter(
            habit__user=self.request.user
        ).select_related("habit")
        habit_id = self.request.query_params.get("habit_id")
        if habit_id is not None:
            habit_id = serializers.IntegerField(
                min_value=1, max_value=9223372036854775807
            ).run_validation(habit_id)
            queryset = queryset.filter(habit_id=habit_id)
        return queryset


class RecordViewSet(HabitRelatedViewSet):
    
    permission_classes = [permissions.IsAuthenticated, IsRecordTemplateOwner]
    queryset = Record.objects.all()
    serializer_class = RecordSerializer


class TemplateViewSet(HabitRelatedViewSet):
    
    permission_classes = [permissions.IsAuthenticated, IsRecordTemplateOwner]
    queryset = Template.objects.all()
    serializer_class = TemplateSerializer
