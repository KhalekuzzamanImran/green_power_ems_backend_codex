from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiParameter, extend_schema

from apps.accounts.models import RoleChoices
from apps.access_control.selectors import get_selected_client
from apps.dashboards.frontend import build_dashboard_analytics, build_dashboard_config, resolve_dashboard_for_client
from apps.dashboards.models import Dashboard, DashboardScope
from apps.dashboards.serializers import DashboardScopeSerializer, DashboardSerializer


class DashboardScopeViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = DashboardScope.objects.filter(is_active=True).order_by("name")
    serializer_class = DashboardScopeSerializer
    search_fields = ("code", "name")
    ordering_fields = ("code", "name", "created_at")


class DashboardViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = Dashboard.objects.all()
    serializer_class = DashboardSerializer
    search_fields = ("code", "name", "client_type__code", "scope__code")
    ordering_fields = ("name", "code", "created_at")

    def get_queryset(self):
        user = self.request.user
        queryset = Dashboard.objects.filter(is_active=True).order_by("name")
        if user.role == RoleChoices.ADMIN:
            return self.apply_filters(queryset)
        if user.role == RoleChoices.OM:
            return self.apply_filters(queryset)
        if user.role == RoleChoices.CLIENT:
            client = get_selected_client(user, self.request.query_params.get("client_id"), require_selection=False)
            if not client:
                return queryset.none()
            queryset = queryset.filter(
                client_type=client.client_type,
                scope=client.dashboard_scope,
            ).distinct()
            return self.apply_filters(queryset)
        return queryset.none()

    def apply_filters(self, queryset):
        client_type_code = self.request.query_params.get("client_type")
        scope_code = self.request.query_params.get("scope")

        if client_type_code:
            queryset = queryset.filter(client_type__code=client_type_code)
        if scope_code:
            queryset = queryset.filter(scope__code=scope_code)
        return queryset

    def _get_client_context(self, request):
        user = request.user
        client_id = request.query_params.get("client_id")
        if user.role != RoleChoices.CLIENT:
            raise PermissionDenied("Dashboard frontend endpoints are available only to client users.")
        return get_selected_client(user, client_id=client_id, require_selection=False)

    @action(detail=False, methods=["get"], url_path="my")
    def my_dashboards(self, request):
        if request.user.role != RoleChoices.CLIENT:
            raise PermissionDenied("Dashboard frontend endpoints are available only to client users.")
        serializer = self.get_serializer(self.get_queryset(), many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], url_path="config")
    @extend_schema(
        parameters=[
            OpenApiParameter(name="client_id", location=OpenApiParameter.QUERY, required=False, type=str),
            OpenApiParameter(name="dashboard_code", location=OpenApiParameter.QUERY, required=False, type=str),
        ]
    )
    def config(self, request):
        client = self._get_client_context(request)
        dashboard_code = request.query_params.get("dashboard_code")
        if not dashboard_code and client:
            dashboard = resolve_dashboard_for_client(client)
            dashboard_code = dashboard.code if dashboard else None

        if not dashboard_code:
            raise ValidationError({"dashboard_code": "dashboard_code is required when client context cannot infer it."})

        return Response(build_dashboard_config(dashboard_code, client=client))

    @action(detail=False, methods=["get"], url_path="analytics")
    @extend_schema(
        parameters=[
            OpenApiParameter(name="client_id", location=OpenApiParameter.QUERY, required=True, type=str),
            OpenApiParameter(name="dashboard_code", location=OpenApiParameter.QUERY, required=False, type=str),
        ]
    )
    def analytics(self, request):
        client = self._get_client_context(request)
        if not client:
            raise ValidationError({"client_id": "client_id is required for analytics."})

        dashboard_code = request.query_params.get("dashboard_code")
        if not dashboard_code:
            dashboard = resolve_dashboard_for_client(client)
            dashboard_code = dashboard.code if dashboard else None
        if not dashboard_code:
            raise ValidationError({"dashboard_code": "No dashboard configuration found for this client."})
        analytics = build_dashboard_analytics(client, dashboard_code)

        return Response(
            {
                "dashboard_code": dashboard_code,
                "client": {
                    "id": str(client.id),
                    "code": client.code,
                    "site_name": client.site_name,
                },
                **analytics,
            }
        )
