from rest_framework import serializers

from external_services.enums import PermissionChoice
from external_services.models import Agent


class IssueTokenSerializer(serializers.Serializer):
    agent_id = serializers.UUIDField()


class CallActionSerializer(serializers.Serializer):
    params = serializers.DictField(required=False, default=dict)


class ResolveSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["approved", "rejected"])
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class PermissionOverrideItemSerializer(serializers.Serializer):
    toolkit = serializers.SlugField()
    action = serializers.SlugField()
    permission = serializers.ChoiceField(choices=PermissionChoice.choices)


class PermissionOverridesSerializer(serializers.Serializer):
    overrides = PermissionOverrideItemSerializer(many=True)


class AgentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Agent
        fields = ["id", "name", "is_active", "created_at"]
