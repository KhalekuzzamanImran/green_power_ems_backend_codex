from rest_framework import viewsets

from apps.access_control.models import OMClientAccess, UserClientAccess
from apps.access_control.serializers import (
    OMClientAccessSerializer,
    UserClientAccessSerializer,
)
from apps.audit_logs.models import AuditAction
from apps.audit_logs.services import write_audit_log
from apps.core.permissions import CanManageUsers


class AuditMixin:
    audit_target_type = None

    def write_audit(self, action, instance, description):
        write_audit_log(
            actor=self.request.user,
            action=action,
            target=instance,
            description=description,
            metadata={"assignment_type": self.audit_target_type},
        )

    def perform_create(self, serializer):
        instance = serializer.save()
        self.write_audit(AuditAction.ASSIGN, instance, f"Created {self.audit_target_type} assignment")

    def perform_update(self, serializer):
        instance = serializer.save()
        self.write_audit(AuditAction.UPDATE, instance, f"Updated {self.audit_target_type} assignment")

    def perform_destroy(self, instance):
        self.write_audit(AuditAction.DELETE, instance, f"Deleted {self.audit_target_type} assignment")
        instance.delete()


class UserClientAccessViewSet(AuditMixin, viewsets.ModelViewSet):
    queryset = UserClientAccess.objects.select_related("user", "client").all()
    serializer_class = UserClientAccessSerializer
    permission_classes = [CanManageUsers]
    audit_target_type = "UserClientAccess"
    search_fields = ("user__username", "user__email", "client__site_name", "client__code")
    ordering_fields = ("created_at", "updated_at")


class OMClientAccessViewSet(AuditMixin, viewsets.ModelViewSet):
    queryset = OMClientAccess.objects.select_related("om_user", "client").all()
    serializer_class = OMClientAccessSerializer
    permission_classes = [CanManageUsers]
    audit_target_type = "OMClientAccess"
    search_fields = ("om_user__username", "om_user__email", "client__site_name", "client__code")
    ordering_fields = ("created_at", "updated_at")
