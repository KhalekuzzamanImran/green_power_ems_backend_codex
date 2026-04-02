from rest_framework import mixins, viewsets

from apps.audit_logs.models import AuditLog
from apps.audit_logs.serializers import AuditLogSerializer
from apps.core.permissions import IsAdminRole


class AuditLogViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = AuditLog.objects.select_related("actor").all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdminRole]
    search_fields = ("action", "target_type", "target_id", "description", "actor__username")
    ordering_fields = ("created_at", "updated_at", "action")

    def get_queryset(self):
        queryset = super().get_queryset()
        action = self.request.query_params.get("action")
        actor_id = self.request.query_params.get("actor")
        target_type = self.request.query_params.get("target_type")
        target_id = self.request.query_params.get("target_id")
        created_from = self.request.query_params.get("created_from")
        created_to = self.request.query_params.get("created_to")

        if action:
            queryset = queryset.filter(action=action)
        if actor_id:
            queryset = queryset.filter(actor_id=actor_id)
        if target_type:
            queryset = queryset.filter(target_type=target_type)
        if target_id:
            queryset = queryset.filter(target_id=target_id)
        if created_from:
            queryset = queryset.filter(created_at__gte=created_from)
        if created_to:
            queryset = queryset.filter(created_at__lte=created_to)

        return queryset.order_by("-created_at")
