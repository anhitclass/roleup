from django.urls import path

from .views import (
    CompleteTaskView,
    RegeneratePlanView,
    ReportContentView,
    TodayPlanView,
    UndoTaskView,
    WeekStatsView,
)

urlpatterns = [
    path("plans/today/", TodayPlanView.as_view(), name="plan-today"),
    path("plans/today/regenerate/", RegeneratePlanView.as_view(), name="plan-regenerate"),
    path("tasks/<int:pk>/complete/", CompleteTaskView.as_view(), name="task-complete"),
    path("tasks/<int:pk>/undo/", UndoTaskView.as_view(), name="task-undo"),
    path("stats/week/", WeekStatsView.as_view(), name="stats-week"),
    path("reports/", ReportContentView.as_view(), name="report-content"),
]
