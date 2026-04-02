from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from apps.devices.metadata import infer_topic_semantics, normalize_topic_payload
from apps.devices.models import Device, Topic, TopicData


class DeviceSerializer(serializers.ModelSerializer):
    client_site_name = serializers.CharField(source="client.site_name", read_only=True)

    class Meta:
        model = Device
        fields = (
            "id",
            "client",
            "client_site_name",
            "name",
            "serial_number",
            "device_type",
            "is_active",
            "installed_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")


class TopicSerializer(serializers.ModelSerializer):
    device_name = serializers.CharField(source="device.name", read_only=True)
    device_serial_number = serializers.CharField(source="device.serial_number", read_only=True)
    client_id = serializers.UUIDField(source="device.client_id", read_only=True)
    topic_metadata = serializers.SerializerMethodField()

    class Meta:
        model = Topic
        fields = (
            "id",
            "device",
            "device_name",
            "device_serial_number",
            "client_id",
            "name",
            "code",
            "description",
            "is_active",
            "topic_metadata",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    @extend_schema_field(
        {
            "type": "object",
            "properties": {
                "display_type": {"type": "string"},
                "value_key": {"type": "string", "nullable": True},
                "unit": {"type": "string", "nullable": True},
                "sample_payload": {"type": "object", "additionalProperties": True},
            },
        }
    )
    def get_topic_metadata(self, obj):
        latest_payload = None
        latest_data = getattr(obj, "_latest_data", None)
        if latest_data is not None:
            latest_payload = latest_data.payload
        elif hasattr(obj, "data_points"):
            latest_data = obj.data_points.order_by("-recorded_at").first()
            latest_payload = latest_data.payload if latest_data else None
        return infer_topic_semantics(obj, latest_payload)

class TopicDataSerializer(serializers.ModelSerializer):
    topic_code = serializers.CharField(source="topic.code", read_only=True)
    device_serial_number = serializers.CharField(source="topic.device.serial_number", read_only=True)
    normalized_payload = serializers.SerializerMethodField()

    class Meta:
        model = TopicData
        fields = (
            "id",
            "topic",
            "topic_code",
            "device_serial_number",
            "payload",
            "normalized_payload",
            "recorded_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_normalized_payload(self, obj):
        return normalize_topic_payload(obj.payload)
