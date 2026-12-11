from django.db import transaction
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from competition.services import ensure_membership, leave_current_league
from core.i18n import request_lang
from planner.services.generator import discard_untouched_plan
from planner.services.timeutils import user_today

from .models import Profile
from .serializers import OnboardingSerializer, ProfileSerializer, RegisterSerializer


def get_profile(user) -> Profile:
    profile, _ = Profile.objects.select_related("persona").get_or_create(user=user)
    return profile


class RegisterView(generics.CreateAPIView):
    permission_classes = [AllowAny]
    serializer_class = RegisterSerializer

    def get_serializer_context(self):
        return {**super().get_serializer_context(), "lang": request_lang(self.request)}

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response(
            {"access": str(refresh.access_token), "refresh": str(refresh)},
            status=status.HTTP_201_CREATED,
        )


class MeView(APIView):
    def get(self, request):
        return Response(ProfileSerializer(get_profile(request.user), context={"lang": request_lang(request)}).data)

    def patch(self, request):
        lang = request_lang(request)
        profile = get_profile(request.user)
        was_solo, old_language, old_persona = profile.solo_mode, profile.language, profile.persona_id
        serializer = ProfileSerializer(profile, data=request.data, partial=True, context={"lang": lang})
        serializer.is_valid(raise_exception=True)
        profile = serializer.save()
        if profile.solo_mode and not was_solo:
            leave_current_league(request.user)
        elif was_solo and not profile.solo_mode and profile.onboarding_complete:
            ensure_membership(request.user)
        if profile.language != old_language or profile.persona_id != old_persona:
            # Aaj ka plan abhi shuru nahi hua toh naya plan nayi bhasha / role model me banega.
            discard_untouched_plan(request.user, user_today(profile))
        return Response(ProfileSerializer(profile, context={"lang": lang}).data)

    def delete(self, request):
        # Privacy: account ke saath saara data (plans, tasks, leagues, badges) delete.
        request.user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class OnboardingView(APIView):
    def post(self, request):
        lang = request_lang(request)
        profile = get_profile(request.user)
        serializer = OnboardingSerializer(profile, data=request.data, context={"lang": lang})
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            profile = serializer.save(onboarding_complete=True)
            if not profile.solo_mode:
                ensure_membership(request.user)
        return Response(ProfileSerializer(profile, context={"lang": lang}).data)
