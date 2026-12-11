from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase
from personas.models import Persona
from planner.models import Task
from planner.services.generator import get_or_create_plan
from planner.services.ai_client import build_user_prompt
from .models import Journey, Program
from .services import planner_stage


@override_settings(ANTHROPIC_API_KEY='', PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class JourneyTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='journey-user', password='test-password')
        self.other = get_user_model().objects.create_user(username='other-user', password='test-password')
        self.persona, _ = Persona.objects.get_or_create(slug='entrepreneur', defaults=dict(name='Entrepreneur', emoji='⭐', tagline='Build', coach_name='Coach'))
        for user in (self.user, self.other):
            profile = user.profile
            profile.persona = self.persona
            profile.language = 'en'
            profile.onboarding_complete = True
            profile.save()
        self.client.force_authenticate(self.user)

    def start(self, **kwargs):
        response = self.client.post('/api/journey/start/', kwargs, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        return response.data

    def test_auth_and_preview(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get('/api/journey/').status_code, 401)
        self.client.force_authenticate(self.user)
        self.assertIsNone(self.client.get('/api/journey/').data['journey'])
        self.assertFalse(Journey.objects.exists())

    def test_roadmap_and_outcomes(self):
        journey = self.start()
        jid = journey['id']
        self.assertEqual([s['start'] for s in journey['stages']], [1,16,31,61])
        self.assertEqual(journey['day'], 1)
        self.assertEqual(self.client.put(f'/api/journey/{jid}/outcomes/1/', {'note':'My future outcome'}, format='json').status_code, 400)
        self.assertEqual(self.client.put(f'/api/journey/{jid}/outcomes/0/', {'note':'short'}, format='json').status_code, 400)
        result = self.client.put(f'/api/journey/{jid}/outcomes/0/', {'note':'I documented three business assumptions.'}, format='json')
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.data['milestones_completed'], 1)
        self.assertEqual(self.client.put(f'/api/journey/{jid}/outcomes/0/', {'note':'I updated the assumptions.'}, format='json').data['milestones_completed'], 1)
        self.assertEqual(self.client.delete(f'/api/journey/{jid}/outcomes/0/').data['milestones_completed'], 0)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.put(f'/api/journey/{jid}/outcomes/0/', {'note':'Not my own milestone'}, format='json').status_code, 404)

    def test_replacement_and_stale_outcome(self):
        old = self.start()
        self.assertEqual(self.client.post('/api/journey/start/', {}, format='json').status_code, 409)
        new = self.start(replace=True)
        self.assertNotEqual(old['id'], new['id'])
        self.assertIsNotNone(Journey.objects.get(pk=old['id']).ended_at)
        self.assertEqual(Journey.objects.filter(ended_at__isnull=True).count(), 1)
        self.assertEqual(self.client.put(f"/api/journey/{old['id']}/outcomes/0/", {'note':'Stale editor content'}, format='json').status_code, 404)

    def test_program_review_and_enrollment(self):
        input_data = {'title':'Business basics', 'description':'A beginner learning program.', 'objectives':['Document a specific learning goal.']*4, 'status':'approved'}
        result = self.client.post('/api/journey/programs/', input_data, format='json')
        self.assertEqual(result.status_code, 201, result.data)
        self.assertEqual(result.data['status'], 'pending')
        pid = result.data['id']
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get('/api/journey/programs/').data, {'programs':[], 'mine':[]})
        self.assertEqual(self.client.post('/api/journey/start/', {'program_id':pid}, format='json').status_code, 404)
        Program.objects.filter(pk=pid).update(status=Program.Status.APPROVED)
        self.assertEqual(len(self.client.get('/api/journey/programs/').data['programs']), 1)
        journey = self.start(program_id=pid)
        self.assertEqual(journey['stages'][0]['objective'], input_data['objectives'][0])
        Program.objects.filter(pk=pid).update(objectives=['Changed objective']*4)
        self.assertEqual(self.client.get('/api/journey/').data['journey']['stages'][0]['objective'], input_data['objectives'][0])

    def test_planner_and_practice_counts(self):
        journey = self.start()
        today = timezone.localdate()
        stage = planner_stage(self.user.profile, today)
        self.assertIsNotNone(stage)
        self.assertIn(stage['objective'], build_user_prompt(self.user.profile, self.persona, today, [], 'same'))
        plan = get_or_create_plan(self.user, today)
        self.assertTrue(plan.tasks.filter(title=stage['action']).exists())
        task = plan.tasks.filter(title=stage['action']).first()
        task.status = Task.Status.DONE
        task.completed_at = timezone.now()
        task.save()
        result = self.client.get('/api/journey/').data['journey']
        self.assertEqual(sum(p['completed'] for p in result['practice']), 1)
        self.assertEqual(sum(p['minutes'] for p in result['practice']), task.duration_min)
        task.status = Task.Status.PENDING
        task.save()
        self.assertEqual(sum(p['completed'] for p in self.client.get('/api/journey/').data['journey']['practice']), 0)
        self.assertEqual(self.user.profile.total_xp, 0)
        Journey.objects.filter(pk=journey['id']).update(started_on=today - timedelta(days=90))
        self.assertIsNone(planner_stage(self.user.profile, today))
        self.assertTrue(self.client.get('/api/journey/').data['journey']['window_complete'])

    def test_persona_mismatch_stops_planner(self):
        self.start()
        profile = self.user.profile
        profile.persona = None
        profile.save(update_fields=['persona'])
        self.assertIsNone(planner_stage(profile, timezone.localdate()))
        self.assertFalse(self.client.get('/api/journey/').data['persona_matches'])
