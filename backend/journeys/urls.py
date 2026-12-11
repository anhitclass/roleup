from django.urls import path
from . import views

urlpatterns = [
    path('journey/', views.current),
    path('journey/start/', views.start),
    path('journey/<int:journey_id>/outcomes/<int:stage>/', views.outcome),
    path('journey/programs/', views.programs),
]
