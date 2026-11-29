from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.i18n import request_lang

from .models import Persona
from .serializers import persona_payload


class PersonaListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        lang = request_lang(request)
        return Response([persona_payload(persona, lang) for persona in Persona.objects.filter(is_active=True)])
