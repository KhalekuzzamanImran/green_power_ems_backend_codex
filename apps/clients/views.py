from django.conf import settings
from django.core.cache import cache
from django.db.models import Max
from django.utils.cache import patch_cache_control, patch_vary_headers
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema

from apps.access_control.models import OMClientAccess
from apps.access_control.selectors import get_accessible_clients_for_client_user, get_selected_client
from apps.accounts.models import RoleChoices
from apps.audit_logs.models import AuditAction
from apps.audit_logs.services import write_audit_log
from apps.clients.models import Client, ClientType
from apps.clients.serializers import ClientSerializer, ClientTypeSerializer
from apps.core.permissions import IsAdminOrReadOnly, IsClientRole
from apps.dashboards.frontend import (
    build_dashboard_analytics,
    build_dashboard_config,
    build_first_widget_dataset,
    resolve_dashboard_for_client,
)


def _build_bootstrap_cache_version(client, dashboard):
    device_agg = client.devices.aggregate(
        latest_device_updated_at=Max("updated_at"),
        latest_topic_updated_at=Max("topics__updated_at"),
        latest_topic_recorded_at=Max("topics__data_points__recorded_at"),
    )
    version_parts = [
        str(client.updated_at.timestamp()) if client.updated_at else "0",
        str(device_agg["latest_device_updated_at"].timestamp()) if device_agg["latest_device_updated_at"] else "0",
        str(device_agg["latest_topic_updated_at"].timestamp()) if device_agg["latest_topic_updated_at"] else "0",
        str(device_agg["latest_topic_recorded_at"].timestamp()) if device_agg["latest_topic_recorded_at"] else "0",
        str(dashboard.updated_at.timestamp()) if dashboard and dashboard.updated_at else "0",
    ]
    return ":".join(version_parts)


def _build_bootstrap_cache_key(user_id, client_id, dashboard_code, version):
    return f"client_frontend_bootstrap:{user_id}:{client_id}:{dashboard_code}:{version}"


def build_client_frontend_bootstrap_payload(client, dashboard):
    client_profile = ClientSerializer(client).data
    dashboard_config = build_dashboard_config(dashboard.code, client=client)
    analytics = build_dashboard_analytics(client, dashboard.code)
    first_widget_dataset = build_first_widget_dataset(client, dashboard.code)
    return {
        "client": client_profile,
        "dashboard": {
            "code": dashboard.code,
            "name": dashboard.name,
            "client_type": dashboard.client_type.code,
            "scope": dashboard.scope.code,
        },
        "dashboard_config": dashboard_config,
        "analytics": analytics,
        "first_widget_dataset": first_widget_dataset,
    }


class ClientTypeViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = ClientType.objects.filter(is_active=True).order_by("name")
    serializer_class = ClientTypeSerializer
    search_fields = ("code", "name")
    ordering_fields = ("name", "code", "created_at")


class ClientViewSet(viewsets.ModelViewSet):
    queryset = Client.objects.all()
    serializer_class = ClientSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ("site_name", "code", "client_type__code", "dashboard_scope__code", "address")
    ordering_fields = ("site_name", "code", "created_at", "updated_at")

    def get_queryset(self):
        user = self.request.user
        queryset = Client.objects.all().order_by("site_name")
        if user.role == RoleChoices.ADMIN:
            return queryset
        if user.role == RoleChoices.OM:
            client_ids = OMClientAccess.objects.filter(om_user=user).values_list("client_id", flat=True)
            return queryset.filter(id__in=client_ids)
        if user.role == RoleChoices.CLIENT:
            return get_accessible_clients_for_client_user(user)
        return queryset.none()

    def perform_create(self, serializer):
        client = serializer.save()
        write_audit_log(
            actor=self.request.user,
            action=AuditAction.CREATE,
            target=client,
            description=f"Created client {client.site_name}",
            metadata={"code": client.code},
        )

    def perform_update(self, serializer):
        client = serializer.save()
        write_audit_log(
            actor=self.request.user,
            action=AuditAction.UPDATE,
            target=client,
            description=f"Updated client {client.site_name}",
            metadata={"code": client.code},
        )

    def perform_destroy(self, instance):
        write_audit_log(
            actor=self.request.user,
            action=AuditAction.DELETE,
            target=instance,
            description=f"Deleted client {instance.site_name}",
            metadata={"code": instance.code},
        )
        instance.delete()

    @action(detail=False, methods=["get"], url_path="my")
    def my_client(self, request):
        if request.user.role != RoleChoices.CLIENT:
            return Response({"detail": "Client access not available."}, status=404)
        client = get_selected_client(request.user, request.query_params.get("client_id"), require_selection=True)
        serializer = self.get_serializer(client)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], url_path="my-clients")
    def my_clients(self, request):
        if request.user.role != RoleChoices.CLIENT:
            return Response({"detail": "Client access not available."}, status=404)
        serializer = self.get_serializer(get_accessible_clients_for_client_user(request.user), many=True)
        return Response(serializer.data)


class ClientFrontendBootstrapView(APIView):
    permission_classes = [IsAuthenticated, IsClientRole]

    @extend_schema(
        tags=["Client Frontend"],
        summary="Bootstrap the client dashboard application",
        parameters=[
            OpenApiParameter(name="client_id", location=OpenApiParameter.QUERY, required=False, type=str),
            OpenApiParameter(name="dashboard_code", location=OpenApiParameter.QUERY, required=False, type=str),
        ],
        responses={
            200: OpenApiResponse(
                response={
                    "type": "object",
                    "properties": {
                        "client": {"type": "object"},
                        "dashboard": {"type": "object"},
                        "dashboard_config": {"type": "object"},
                        "analytics": {"type": "object"},
                        "first_widget_dataset": {"type": "object", "nullable": True},
                    },
                }
            )
        },
    )
    def get(self, request):
        client = get_selected_client(
            request.user,
            request.query_params.get("client_id"),
            require_selection=True,
        )
        dashboard = resolve_dashboard_for_client(client, request.query_params.get("dashboard_code"))
        if not dashboard:
            return Response(
                {"detail": "No active dashboard is configured for the selected client."},
                status=404,
            )

        cache_version = _build_bootstrap_cache_version(client, dashboard)
        cache_key = _build_bootstrap_cache_key(
            request.user.id,
            client.id,
            dashboard.code,
            cache_version,
        )
        payload = cache.get(cache_key)
        cache_hit = payload is not None
        if payload is None:
            payload = build_client_frontend_bootstrap_payload(client, dashboard)
            cache.set(cache_key, payload, timeout=settings.CLIENT_FRONTEND_BOOTSTRAP_CACHE_TIMEOUT)

        response = Response(payload)
        patch_cache_control(
            response,
            private=True,
            max_age=settings.CLIENT_FRONTEND_BOOTSTRAP_CACHE_TIMEOUT,
        )
        response["Cache-Control"] = f'{response["Cache-Control"]}, stale-while-revalidate=30'
        patch_vary_headers(response, ["Authorization"])
        response["X-Client-Bootstrap-Cache"] = "HIT" if cache_hit else "MISS"
        return response
