from django.utils import timezone
from rest_framework import serializers

from core.i18n import DEFAULT_LANG, persona_text

from .models import DailyPlan, Task
from .services.generator import MAX_REGENERATIONS
from .services.scoring import DAILY_CAP, task_window


class TaskSerializer(serializers.ModelSerializer):
    time = serializers.TimeField(format="%H:%M")
    opens_at = serializers.SerializerMethodField()
    late_after = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            "id",
            "time",
            "title",
            "why",
            "pillar",
            "duration_min",
            "points",
            "proof",
            "status",
            "awarded_points",
            "was_late",
            "completed_at",
            "opens_at",
            "late_after",
        ]

    def _window(self, obj):
        return task_window(obj.plan.date, obj, self.context["profile"])

    def get_opens_at(self, obj):
        return timezone.localtime(self._window(obj)[0]).isoformat()

    def get_late_after(self, obj):
        return timezone.localtime(self._window(obj)[1]).isoformat()


class PlanSerializer(serializers.ModelSerializer):
    tasks = serializers.SerializerMethodField()
    persona = serializers.SerializerMethodField()
    daily_cap = serializers.SerializerMethodField()
    can_regenerate = serializers.SerializerMethodField()

    class Meta:
        model = DailyPlan
        fields = [
            "id",
            "date",
            "source",
            "coach_message",
            "persona",
            "points_earned",
            "daily_cap",
            "perfect_bonus_awarded",
            "bonus_points",
            "can_regenerate",
            "tasks",
        ]

    def get_tasks(self, obj):
        tasks = sorted(obj.tasks.all(), key=lambda task: task.order)
        return TaskSerializer(tasks, many=True, context=self.context).data

    def get_persona(self, obj):
        persona = obj.persona
        if not persona:
            return None
        text = persona_text(persona, self.context.get("lang", DEFAULT_LANG))
        return {
            "slug": persona.slug,
            "name": text["name"],
            "emoji": persona.emoji,
            "color": persona.color,
            "coach_name": text["coach_name"],
        }

    def get_daily_cap(self, obj):
        return DAILY_CAP

    def get_can_regenerate(self, obj):
        has_done = any(task.status == Task.Status.DONE for task in obj.tasks.all())
        return obj.regenerations < MAX_REGENERATIONS and not has_done
