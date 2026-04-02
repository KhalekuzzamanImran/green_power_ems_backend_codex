import json
import time

from django.http import StreamingHttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema

from apps.access_control.models import OMClientAccess
from apps.access_control.selectors import get_selected_client
from apps.accounts.models import RoleChoices
from apps.audit_logs.models import AuditAction
from apps.audit_logs.services import write_audit_log
from apps.devices.metadata import infer_topic_semantics
from apps.core.permissions import IsAdminOrReadOnly
from apps.devices.models import Device, Topic, TopicData
from apps.devices.serializers import DeviceSerializer, TopicDataSerializer, TopicSerializer


def get_accessible_devices(user, client_id=None, require_selection=False):
    queryset = Device.objects.select_related("client").all()
    if user.role == RoleChoices.ADMIN:
        return queryset
    if user.role == RoleChoices.OM:
        client_ids = OMClientAccess.objects.filter(om_user=user).values_list("client_id", flat=True)
        return queryset.filter(client_id__in=client_ids)
    if user.role == RoleChoices.CLIENT:
        client = get_selected_client(user, client_id=client_id, require_selection=require_selection)
        if client:
            return queryset.filter(client_id=client.id)
        return queryset.none()
    return queryset.none()


def get_accessible_topics(user, client_id=None, require_selection=False):
    return Topic.objects.filter(device__in=get_accessible_devices(user, client_id, require_selection)).select_related(
        "device",
        "device__client",
    )


def get_accessible_topic_data(user, client_id=None, require_selection=False):
    return TopicData.objects.filter(topic__in=get_accessible_topics(user, client_id, require_selection)).select_related(
        "topic",
        "topic__device",
    )

class DeviceViewSet(viewsets.ModelViewSet):
    queryset = Device.objects.all()
    serializer_class = DeviceSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ("name", "serial_number", "client__site_name", "client__code")
    ordering_fields = ("name", "serial_number", "created_at", "installed_at")

    def get_queryset(self):
        queryset = get_accessible_devices(
            self.request.user,
            client_id=self.request.query_params.get("client_id"),
            require_selection=self.request.user.role == RoleChoices.CLIENT,
        )
        client_id = self.request.query_params.get("client_id")
        device_type = self.request.query_params.get("device_type")
        if client_id:
            queryset = queryset.filter(client_id=client_id)
        if device_type:
            queryset = queryset.filter(device_type=device_type)
        return queryset.order_by("name")

    def perform_create(self, serializer):
        device = serializer.save()
        write_audit_log(
            actor=self.request.user,
            action=AuditAction.CREATE,
            target=device,
            description=f"Created device {device.serial_number}",
            metadata={"serial_number": device.serial_number, "client_id": str(device.client_id)},
        )

    def perform_update(self, serializer):
        device = serializer.save()
        write_audit_log(
            actor=self.request.user,
            action=AuditAction.UPDATE,
            target=device,
            description=f"Updated device {device.serial_number}",
            metadata={"serial_number": device.serial_number, "client_id": str(device.client_id)},
        )

    def perform_destroy(self, instance):
        write_audit_log(
            actor=self.request.user,
            action=AuditAction.DELETE,
            target=instance,
            description=f"Deleted device {instance.serial_number}",
            metadata={"serial_number": instance.serial_number, "client_id": str(instance.client_id)},
        )
        instance.delete()

    @action(detail=True, methods=["get"], url_path="topics")
    def topics(self, request, pk=None):
        device = get_object_or_404(self.get_queryset(), pk=pk)
        queryset = device.topics.filter(is_active=True).order_by("name")
        serializer = TopicSerializer(queryset, many=True)
        return Response(serializer.data)


class TopicViewSet(viewsets.ModelViewSet):
    queryset = Topic.objects.all()
    serializer_class = TopicSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ("name", "code", "description", "device__name", "device__serial_number")
    ordering_fields = ("name", "code", "created_at", "updated_at")

    def get_queryset(self):
        queryset = get_accessible_topics(
            self.request.user,
            client_id=self.request.query_params.get("client_id"),
            require_selection=self.request.user.role == RoleChoices.CLIENT,
        ).filter(is_active=True)
        queryset = queryset.prefetch_related("data_points")
        device_id = self.request.query_params.get("device_id")
        client_id = self.request.query_params.get("client_id")
        topic_code = self.request.query_params.get("topic_code")
        if device_id:
            queryset = queryset.filter(device_id=device_id)
        if client_id:
            queryset = queryset.filter(device__client_id=client_id)
        if topic_code:
            queryset = queryset.filter(code=topic_code)
        return queryset.order_by("name")

    def perform_create(self, serializer):
        topic = serializer.save()
        write_audit_log(
            actor=self.request.user,
            action=AuditAction.CREATE,
            target=topic,
            description=f"Created topic {topic.code}",
            metadata={"code": topic.code, "device_id": str(topic.device_id)},
        )

    def perform_update(self, serializer):
        topic = serializer.save()
        write_audit_log(
            actor=self.request.user,
            action=AuditAction.UPDATE,
            target=topic,
            description=f"Updated topic {topic.code}",
            metadata={"code": topic.code, "device_id": str(topic.device_id)},
        )

    def perform_destroy(self, instance):
        write_audit_log(
            actor=self.request.user,
            action=AuditAction.DELETE,
            target=instance,
            description=f"Deleted topic {instance.code}",
            metadata={"code": instance.code, "device_id": str(instance.device_id)},
        )
        instance.delete()

    @action(detail=True, methods=["get"], url_path="data")
    def data(self, request, pk=None):
        topic = get_object_or_404(self.get_queryset(), pk=pk)
        queryset = topic.data_points.all()
        recorded_from = request.query_params.get("from")
        recorded_to = request.query_params.get("to")
        limit = request.query_params.get("limit")
        if recorded_from:
            queryset = queryset.filter(recorded_at__gte=recorded_from)
        if recorded_to:
            queryset = queryset.filter(recorded_at__lte=recorded_to)
        if limit:
            queryset = queryset[: int(limit)]
        serializer = TopicDataSerializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["get"], url_path="data/latest")
    def latest_data(self, request, pk=None):
        topic = get_object_or_404(self.get_queryset(), pk=pk)
        data = topic.data_points.order_by("-recorded_at").first()
        serializer = TopicDataSerializer(data)
        return Response(serializer.data if data else None)


class TopicDataViewSet(mixins.CreateModelMixin, mixins.RetrieveModelMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = TopicData.objects.all()
    serializer_class = TopicDataSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ("topic__code", "topic__name", "topic__device__serial_number")
    ordering_fields = ("recorded_at", "created_at")

    def get_queryset(self):
        queryset = get_accessible_topic_data(
            self.request.user,
            client_id=self.request.query_params.get("client_id"),
            require_selection=self.request.user.role == RoleChoices.CLIENT,
        )
        topic_id = self.request.query_params.get("topic_id")
        topic_code = self.request.query_params.get("topic_code")
        device_id = self.request.query_params.get("device_id")
        if topic_id:
            queryset = queryset.filter(topic_id=topic_id)
        if topic_code:
            queryset = queryset.filter(topic__code=topic_code)
        if device_id:
            queryset = queryset.filter(topic__device_id=device_id)
        return queryset.order_by("-recorded_at")

    def perform_create(self, serializer):
        topic_data = serializer.save()
        write_audit_log(
            actor=self.request.user,
            action=AuditAction.CREATE,
            target=topic_data,
            description=f"Created topic data for {topic_data.topic.code}",
            metadata={
                "topic_id": str(topic_data.topic_id),
                "topic_code": topic_data.topic.code,
                "recorded_at": topic_data.recorded_at.isoformat(),
            },
        )


class TopicDataStreamView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="topic_data_stream",
        parameters=[
            OpenApiParameter(name="client_id", location=OpenApiParameter.QUERY, required=False, type=str),
            OpenApiParameter(name="topic_code", location=OpenApiParameter.QUERY, required=True, type=str),
        ],
        responses={
            200: OpenApiResponse(
                response={
                    "type": "string",
                    "description": "Server-Sent Events stream. Emits snapshot, update, and heartbeat events.",
                }
            ),
            400: OpenApiResponse(description="topic_code is required."),
            404: OpenApiResponse(description="Topic is not accessible for the authenticated user."),
        },
    )
    def get(self, request):
        if request.user.role != RoleChoices.CLIENT:
            return Response(
                {"detail": "Realtime dashboard stream is available only to client users."},
                status=403,
            )
        client_id = request.query_params.get("client_id")
        topic_code = request.query_params.get("topic_code")
        if not topic_code:
            return Response({"detail": "topic_code is required."}, status=400)

        accessible_topic = get_accessible_topics(
            request.user,
            client_id=client_id,
            require_selection=request.user.role == RoleChoices.CLIENT,
        ).filter(code=topic_code).first()
        if not accessible_topic:
            return Response({"detail": "You do not have access to the requested topic."}, status=404)

        def event_stream():
            latest = accessible_topic.data_points.order_by("-recorded_at").first()
            last_seen_id = str(latest.id) if latest else None

            def build_payload(topic_data):
                return {
                    "topic_code": accessible_topic.code,
                    "topic_name": accessible_topic.name,
                    "device_serial_number": accessible_topic.device.serial_number,
                    "topic_metadata": infer_topic_semantics(accessible_topic, topic_data.payload if topic_data else None),
                    "latest_payload": topic_data.payload if topic_data else None,
                    "recorded_at": topic_data.recorded_at.isoformat() if topic_data else None,
                }

            yield f"event: snapshot\ndata: {json.dumps(build_payload(latest))}\n\n"
            while True:
                latest = accessible_topic.data_points.order_by("-recorded_at").first()
                latest_id = str(latest.id) if latest else None
                if latest_id and latest_id != last_seen_id:
                    last_seen_id = latest_id
                    yield f"event: update\ndata: {json.dumps(build_payload(latest))}\n\n"
                yield "event: heartbeat\ndata: {}\n\n"
                time.sleep(5)

        response = StreamingHttpResponse(event_stream(), content_type="text/event-stream")
        response["Cache-Control"] = "no-cache"
        response["X-Accel-Buffering"] = "no"
        return response
