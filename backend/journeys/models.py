from django.conf import settings
from django.db import models
from django.db.models import Q


class Program(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending review'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'

    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='creator_programs')
    persona = models.ForeignKey('personas.Persona', on_delete=models.CASCADE)
    title = models.CharField(max_length=100)
    description = models.CharField(max_length=500)
    objectives = models.JSONField(default=list)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class Journey(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='journeys')
    persona = models.ForeignKey('personas.Persona', null=True, on_delete=models.SET_NULL)
    program = models.ForeignKey(Program, null=True, blank=True, on_delete=models.SET_NULL)
    is_creator_program = models.BooleanField(default=False)
    title = models.CharField(max_length=140)
    stages = models.JSONField(default=list)  # Snapshot; changes to programs never rewrite progress.
    started_on = models.DateField()
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['user'], condition=Q(ended_at__isnull=True), name='one_active_journey_per_user')]


class Outcome(models.Model):
    journey = models.ForeignKey(Journey, on_delete=models.CASCADE, related_name='outcomes')
    stage = models.PositiveSmallIntegerField()
    note = models.CharField(max_length=500)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['journey', 'stage'], name='one_outcome_per_journey_stage')]
