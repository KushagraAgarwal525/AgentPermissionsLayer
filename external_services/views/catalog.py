from rest_framework.response import Response
from rest_framework.views import APIView

from external_services.models import Toolkit
from external_services.permissions import IsAgentAuthenticated
from external_services.services.toolkit_service import ToolkitService


class ToolkitListView(APIView):
    permission_classes = [IsAgentAuthenticated]

    def get(self, request):
        return Response({"toolkits": ToolkitService.list_toolkits()})


class ActionListView(APIView):
    permission_classes = [IsAgentAuthenticated]

    def get(self, request, toolkit):
        try:
            data = ToolkitService.list_actions(toolkit, agent=request.agent)
        except Toolkit.DoesNotExist:
            return Response(
                {"status": "error", "code": "not_found", "message": "Toolkit not found."},
                status=404,
            )
        return Response(data)


class ActionSchemaView(APIView):
    permission_classes = [IsAgentAuthenticated]

    def get(self, request, toolkit, action):
        from external_services.models import Action

        try:
            data = ToolkitService.get_schema(toolkit, action)
        except Action.DoesNotExist:
            return Response(
                {"status": "error", "code": "not_found", "message": "Action not found."},
                status=404,
            )
        return Response(data)
