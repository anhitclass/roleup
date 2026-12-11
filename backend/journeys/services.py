from datetime import timedelta
from django.db.models import Count, Sum
from planner.models import Task
from .models import Journey, Program


def active_journey(user_id):
    return Journey.objects.filter(user_id=user_id, ended_at__isnull=True).first()


def stage_for(journey, day):
    elapsed = (day - journey.started_on).days + 1
    if elapsed < 1 or elapsed > 90:
        return None
    return next((stage for stage in journey.stages if stage['start'] <= elapsed <= stage['end']), None)


def planner_stage(profile, day):
    journey = active_journey(profile.user_id)
    if journey and journey.persona_id == profile.persona_id:
        if journey.is_creator_program and not Program.objects.filter(pk=journey.program_id, status=Program.Status.APPROVED).exists():
            return None
        return stage_for(journey, day)
    return None


def payload(journey, today):
    day = max(1, min(90, (today - journey.started_on).days + 1))
    outcomes = {o.stage: o.note for o in journey.outcomes.all()}
    tasks = Task.objects.filter(plan__user_id=journey.user_id, plan__persona_id=journey.persona_id,
                                plan__date__gte=journey.started_on, plan__date__lte=min(today, journey.started_on + timedelta(days=89)),
                                status=Task.Status.DONE, completed_at__gte=journey.started_at)
    grouped = {r['pillar']: r for r in tasks.values('pillar').annotate(completed=Count('id'), minutes=Sum('duration_min'))}
    stages = [{**s, 'note': outcomes.get(s['index']), 'unlocked': s['start'] <= day} for s in journey.stages]
    return dict(id=journey.pk, title=journey.title, program_id=journey.program_id, persona_id=journey.persona_id,
                started_on=journey.started_on, day=day, window_complete=(today-journey.started_on).days >= 90,
                milestones_completed=len(outcomes), stages=stages,
                practice=[dict(pillar=p, completed=grouped.get(p, {}).get('completed', 0), minutes=grouped.get(p, {}).get('minutes', 0)) for p in ('body','mind','skill','discipline')])
