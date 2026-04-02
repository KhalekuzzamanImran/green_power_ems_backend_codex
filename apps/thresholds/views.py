from rest_framework import viewsets
from rest_framework.exceptions import ValidationError

from apps.audit_logs.models import AuditAction
from apps.audit_logs.services import write_audit_log
from apps.core.permissions import CanSetThreshold
from apps.devices.views import get_accessible_devices
from apps.thresholds.models import DeviceThreshold
from apps.thresholds.serializers import DeviceThresholdSerializer


class DeviceThresholdViewSet(viewsets.ModelViewSet):
    queryset = DeviceThreshold.objects.all()
    serializer_class = DeviceThresholdSerializer
    permission_classes = [CanSetThreshold]
    search_fields = ("key", "device__serial_number", "device__name", "unit")
    ordering_fields = ("key", "created_at", "updated_at", "value")

    def get_queryset(self):
        queryset = DeviceThreshold.objects.filter(device__in=get_accessible_devices(self.request.user)).select_related(
            "device",
            "updated_by",
        )
        device_id = self.request.query_params.get("device_id")
        threshold_key = self.request.query_params.get("key")
        if device_id:
            queryset = queryset.filter(device_id=device_id)
        if threshold_key:
            queryset = queryset.filter(key=threshold_key)
        return queryset

    def perform_create(self, serializer):
        device = serializer.validated_data["device"]
        if not get_accessible_devices(self.request.user).filter(pk=device.pk).exists():
            raise ValidationError("You do not have access to this device.")
        threshold = serializer.save(updated_by=self.request.user)
        write_audit_log(
            actor=self.request.user,
            action=AuditAction.THRESHOLD_UPDATE,
            target=threshold,
            description=f"Created threshold {threshold.key}",
            metadata={"device_id": str(threshold.device_id), "key": threshold.key, "value": str(threshold.value)},
        )

    def perform_update(self, serializer):
        device = serializer.instance.device
        if not get_accessible_devices(self.request.user).filter(pk=device.pk).exists():
            raise ValidationError("You do not have access to this device.")
        threshold = serializer.save(updated_by=self.request.user)
        write_audit_log(
            actor=self.request.user,
            action=AuditAction.THRESHOLD_UPDATE,
            target=threshold,
            description=f"Updated threshold {threshold.key}",
            metadata={"device_id": str(threshold.device_id), "key": threshold.key, "value": str(threshold.value)},
        )

    def perform_destroy(self, instance):
        if not get_accessible_devices(self.request.user).filter(pk=instance.device_id).exists():
            raise ValidationError("You do not have access to this device.")
        write_audit_log(
            actor=self.request.user,
            action=AuditAction.DELETE,
            target=instance,
            description=f"Deleted threshold {instance.key}",
            metadata={"device_id": str(instance.device_id), "key": instance.key, "value": str(instance.value)},
        )
        instance.delete()
