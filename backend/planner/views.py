from collections import Counter
from datetime import timedelta

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.views import get_profile
from core.i18n import request_lang, tr, weekday_labels

from .models import ContentReport, DailyPlan, Task
from .serializers import PlanSerializer
from .services.generator import RegenerateNotAllowed, get_or_create_plan, regenerate_plan
from .services.guardrails import PILLARS
from .services.scoring import ScoringError, complete_task, undo_task
from .services.timeutils import user_today

ERROR_STATUS = {"task_not_found": status.HTTP_404_NOT_FOUND, "too_fast": status.HTTP_429_TOO_MANY_REQUESTS}


def _plan_response(plan, profile, lang):
    plan = DailyPlan.objects.select_related("persona").prefetch_related("tasks").get(pk=plan.pk)
    return Response(PlanSerializer(plan, context={"profile": profile, "lang": lang}).data)


def _needs_onboarding(profile, lang):
    if not profile.onboarding_complete or profile.persona is None:
        return Response({"detail": tr("onboarding_first", lang)}, status=status.HTTP_400_BAD_REQUEST)
    return None


def _scoring_error(exc: ScoringError, lang: str) -> Response:
    return Response(
        {"detail": tr(exc.code, lang, **exc.params), "code": exc.code},
        status=ERROR_STATUS.get(exc.code, status.HTTP_400_BAD_REQUEST),
    )


class TodayPlanView(APIView):
    def get(self, request):
        lang = request_lang(request)
        profile = get_profile(request.user)
        blocked = _needs_onboarding(profile, lang)
        if blocked:
            return blocked
        plan = get_or_create_plan(request.user, user_today(profile))
        return _plan_response(plan, profile, lang)


class RegeneratePlanView(APIView):
    def post(self, request):
        lang = request_lang(request)
        profile = get_profile(request.user)
        blocked = _needs_onboarding(profile, lang)
        if blocked:
            return blocked
        try:
            plan = regenerate_plan(request.user, user_today(profile))
        except RegenerateNotAllowed as exc:
            return Response({"detail": tr(exc.code, lang), "code": exc.code}, status=status.HTTP_400_BAD_REQUEST)
        return _plan_response(plan, profile, lang)


class CompleteTaskView(APIView):
    def post(self, request, pk):
        lang = request_lang(request)
        try:
            return Response(complete_task(request.user, pk, lang=lang))
        except ScoringError as exc:
            return _scoring_error(exc, lang)


class UndoTaskView(APIView):
    def post(self, request, pk):
        lang = request_lang(request)
        try:
            return Response(undo_task(request.user, pk, lang=lang))
        except ScoringError as exc:
            return _scoring_error(exc, lang)


class WeekStatsView(APIView):
    """Pichhle 7 din: har din kitne tasks hue, points, aur kaunse pillar par kaam hua."""

    def get(self, request):
        labels = weekday_labels(request_lang(request))
        profile = get_profile(request.user)
        today = user_today(profile)
        start = today - timedelta(days=6)
        plans = {
            plan.date: plan
            for plan in DailyPlan.objects.filter(user=request.user, date__gte=start, date__lte=today).prefetch_related("tasks")
        }
        pillars = Counter()
        days = []
        for index in range(7):
            day = start + timedelta(days=index)
            plan = plans.get(day)
            tasks = list(plan.tasks.all()) if plan else []
            done = [task for task in tasks if task.status == Task.Status.DONE]
            pillars.update(task.pillar for task in done)
            days.append(
                {
                    "date": day,
                    "label": labels[day.weekday()],
                    "done": len(done),
                    "total": len(tasks),
                    "points": plan.points_earned if plan else 0,
                }
            )
        return Response(
            {
                "days": days,
                "pillars": {pillar: pillars.get(pillar, 0) for pillar in PILLARS},
                "week_points": sum(day["points"] for day in days),
            }
        )


def _as_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


class ReportContentView(APIView):
    """App me "Report" dabane par: user AI ka galat ya unsafe content flag karta hai."""

    def post(self, request):
        lang = request_lang(request)
        kind = request.data.get("kind")
        reason = request.data.get("reason")
        if kind not in ContentReport.Kind.values or reason not in ContentReport.Reason.values:
            return Response({"detail": tr("report_invalid", lang)}, status=status.HTTP_400_BAD_REQUEST)

        task = None
        if kind == ContentReport.Kind.TASK:
            task = (
                Task.objects.select_related("plan")
                .filter(pk=_as_int(request.data.get("task_id")), plan__user=request.user)
                .first()
            )
            plan = task.plan if task else None
            content = f"{task.title}: {task.why}" if task else ""
        else:
            plan = DailyPlan.objects.filter(pk=_as_int(request.data.get("plan_id")), user=request.user).first()
            content = plan.coach_message if plan else ""
        if plan is None:
            return Response({"detail": tr("report_missing", lang)}, status=status.HTTP_404_NOT_FOUND)

        ContentReport.objects.create(
            user=request.user,
            plan=plan,
            task=task,
            kind=kind,
            reason=reason,
            content=content[:500],
            source=plan.source,
        )
        return Response({"detail": tr("report_thanks", lang)}, status=status.HTTP_201_CREATED)
