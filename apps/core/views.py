from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import OpenApiResponse, extend_schema


class ApiRootView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        operation_id="api_root",
        auth=[],
        responses={
            200: OpenApiResponse(
                response={
                    "type": "object",
                    "properties": {
                        "service": {"type": "string"},
                        "status": {"type": "string"},
                        "docs": {"type": "object"},
                        "entrypoints": {"type": "object"},
                    },
                }
            )
        },
    )
    def get(self, request):
        return Response(
            {
                "service": "Green Power EMS API",
                "status": "ok",
                "docs": {
                    "schema": request.build_absolute_uri("/api/schema/"),
                    "swagger": request.build_absolute_uri("/api/docs/swagger/"),
                    "redoc": request.build_absolute_uri("/api/docs/redoc/"),
                },
                "entrypoints": {
                    "client_login": request.build_absolute_uri("/api/v1/client-auth/login/"),
                    "client_me": request.build_absolute_uri("/api/v1/client-auth/me/"),
                    "client_bootstrap": request.build_absolute_uri("/api/v1/client-frontend/bootstrap/"),
                    "dashboard_config": request.build_absolute_uri("/api/v1/dashboards/config/"),
                    "dashboard_analytics": request.build_absolute_uri("/api/v1/dashboards/analytics/"),
                    "realtime_stream": request.build_absolute_uri("/api/v1/realtime/topic-data/stream/"),
                },
            }
        )
