from django.db import transaction
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError, NotFound
from rest_framework.response import Response
from accounts.models import Profile
from planner.services.guardrails import is_unsafe
from .models import Journey, Outcome, Program
from .roadmaps import make_stages
from .services import active_journey, payload


class StartInput(serializers.Serializer):
    program_id = serializers.IntegerField(required=False, min_value=1)
    replace = serializers.BooleanField(default=False)


class OutcomeInput(serializers.Serializer):
    note = serializers.CharField(max_length=500, min_length=10)


class ProgramInput(serializers.Serializer):
    title = serializers.CharField(max_length=100, min_length=3)
    description = serializers.CharField(max_length=500, min_length=10)
    objectives = serializers.ListField(child=serializers.CharField(max_length=240, min_length=10), min_length=4, max_length=4)

    def validate(self, attrs):
        if any(is_unsafe(s) for s in [attrs['title'], attrs['description'], *attrs['objectives']]):
            raise serializers.ValidationError('Program contains potentially unsafe content.')
        return attrs


def program_data(p):
    return dict(id=p.pk, title=p.title, description=p.description, creator=p.creator.username,
                persona=p.persona.name, objectives=p.objectives, status=p.status)


@api_view(['GET'])
def current(request):
    journey = active_journey(request.user.pk)
    profile = request.user.profile
    return Response({'journey': payload(journey, timezone.localdate()) if journey else None,
                     'persona_matches': not journey or journey.persona_id == profile.persona_id,
                     'persona': profile.persona.name if profile.persona else None})


@api_view(['POST'])
def start(request):
    data = StartInput(data=request.data)
    data.is_valid(raise_exception=True)
    with transaction.atomic():
        profile = Profile.objects.select_for_update().get(user=request.user)
        if not profile.persona or not profile.persona.is_active:
            raise ValidationError('Choose an active role model first.')
        program = None
        if 'program_id' in data.validated_data:
            program = Program.objects.filter(pk=data.validated_data['program_id'], status=Program.Status.APPROVED, persona=profile.persona).first()
            if not program:
                raise NotFound('Approved program not found for your role model.')
        old = active_journey(request.user.pk)
        if old and not data.validated_data['replace']:
            return Response({'detail': 'You already have a journey. Confirm replacement first.'}, status=status.HTTP_409_CONFLICT)
        if old:
            old.ended_at = timezone.now()
            old.save(update_fields=['ended_at'])
        journey = Journey.objects.create(user=request.user, persona=profile.persona, program=program, is_creator_program=program is not None,
                                         title=program.title if program else f'90-Day {profile.persona.name} Journey',
                                         stages=make_stages(profile.persona, program.objectives if program else None), started_on=timezone.localdate())
    return Response(payload(journey, timezone.localdate()), status=status.HTTP_201_CREATED)


@api_view(['PUT', 'DELETE'])
def outcome(request, journey_id, stage):
    with transaction.atomic():
        # Same lock order as starting a journey. Never mutate an archived journey.
        Profile.objects.select_for_update().get(user=request.user)
        journey = active_journey(request.user.pk)
        if not journey or journey.pk != journey_id or stage not in range(len(journey.stages)):
            raise NotFound('Milestone not found.')
        if (timezone.localdate() - journey.started_on).days + 1 < journey.stages[stage]['start']:
            raise ValidationError('This milestone is not unlocked yet.')
        if request.method == 'DELETE':
            journey.outcomes.filter(stage=stage).delete()
        else:
            data = OutcomeInput(data=request.data)
            data.is_valid(raise_exception=True)
            Outcome.objects.update_or_create(journey=journey, stage=stage, defaults={'note': data.validated_data['note']})
    return Response(payload(journey, timezone.localdate()))


@api_view(['GET', 'POST'])
def programs(request):
    profile = request.user.profile
    if request.method == 'GET':
        published = Program.objects.filter(status=Program.Status.APPROVED, persona=profile.persona, persona__is_active=True).select_related('creator','persona').order_by('-id')[:100]
        own = Program.objects.filter(creator=request.user).select_related('creator','persona').order_by('-id')[:100]
        return Response({'programs': [program_data(p) for p in published], 'mine': [program_data(p) for p in own]})
    data = ProgramInput(data=request.data)
    data.is_valid(raise_exception=True)
    with transaction.atomic():
        profile = Profile.objects.select_for_update().get(user=request.user)
        if not profile.persona or not profile.persona.is_active:
            raise ValidationError('Choose an active role model first.')
        if Program.objects.filter(creator=request.user, status=Program.Status.PENDING).count() >= 5:
            raise ValidationError('You already have five programs awaiting review.')
        program = Program.objects.create(creator=request.user, persona=profile.persona, **data.validated_data)
    return Response(program_data(program), status=status.HTTP_201_CREATED)
