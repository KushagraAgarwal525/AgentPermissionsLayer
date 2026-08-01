from rest_framework.response import Response
from rest_framework.views import APIView

from external_services.permissions import IsAgentAuthenticated
from external_services.serializers import CallActionSerializer
from external_services.services.call_service import CallService


class CallActionView(APIView):
    permission_classes = [IsAgentAuthenticated]

    def post(self, request, toolkit, action):
        serializer = CallActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = CallService().call(
            agent=request.agent,
            toolkit_slug=toolkit,
            action_slug=action,
            params=serializer.validated_data.get("params") or {},
        )
        return Response(result.body, status=result.http_status)
