from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from rest_framework import viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.accounts.models import User
from apps.accounts.serializers import (
    AuditTokenObtainPairSerializer,
    ClientFrontendMeSerializer,
    ClientFrontendTokenObtainPairSerializer,
    MeSerializer,
    UserCreateSerializer,
    UserSerializer,
)
from apps.audit_logs.models import AuditAction
from apps.audit_logs.services import write_audit_log
from apps.core.permissions import CanManageUsers, IsClientRole


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by("username")
    permission_classes = [CanManageUsers]
    search_fields = ("username", "email", "first_name", "last_name", "role")
    ordering_fields = ("username", "email", "created_at", "updated_at")

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        return UserSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        role = self.request.query_params.get("role")
        if role:
            queryset = queryset.filter(role=role)
        return queryset

    def perform_create(self, serializer):
        user = serializer.save()
        write_audit_log(
            actor=self.request.user,
            action=AuditAction.CREATE,
            target=user,
            description=f"Created user {user.username}",
            metadata={"role": user.role},
        )

    def perform_update(self, serializer):
        user = serializer.save()
        write_audit_log(
            actor=self.request.user,
            action=AuditAction.UPDATE,
            target=user,
            description=f"Updated user {user.username}",
            metadata={"role": user.role},
        )

    def perform_destroy(self, instance):
        write_audit_log(
            actor=self.request.user,
            action=AuditAction.DELETE,
            target=instance,
            description=f"Deleted user {instance.username}",
            metadata={"role": instance.role},
        )
        instance.delete()


@extend_schema(
    tags=["Auth"],
    summary="Get current user bootstrap payload",
    responses={200: MeSerializer},
)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me_view(request):
    serializer = MeSerializer(request.user)
    return Response(serializer.data)


@extend_schema(
    tags=["Client Frontend"],
    summary="Get client dashboard bootstrap payload",
    responses={200: ClientFrontendMeSerializer},
)
@api_view(["GET"])
@permission_classes([IsAuthenticated, IsClientRole])
def client_me_view(request):
    serializer = ClientFrontendMeSerializer(request.user, context={"request": request})
    return Response(serializer.data)


class DocumentedTokenObtainPairView(TokenObtainPairView):
    serializer_class = AuditTokenObtainPairSerializer

    @extend_schema(
        tags=["Auth"],
        summary="Login and obtain JWT tokens",
        responses={
            200: OpenApiResponse(
                description="JWT token pair",
                examples=[
                    OpenApiExample(
                        "Token pair",
                        value={
                            "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.refresh",
                            "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.access",
                        },
                    )
                ],
            )
        },
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class DocumentedTokenRefreshView(TokenRefreshView):
    @extend_schema(tags=["Auth"], summary="Refresh JWT access token")
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class ClientFrontendTokenObtainPairView(TokenObtainPairView):
    serializer_class = ClientFrontendTokenObtainPairSerializer

    @extend_schema(
        tags=["Client Frontend"],
        summary="Login to the client dashboard and obtain JWT tokens",
        responses={
            200: OpenApiResponse(
                description="JWT token pair for client dashboard access",
                examples=[
                    OpenApiExample(
                        "Client token pair",
                        value={
                            "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.refresh",
                            "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.access",
                        },
                    )
                ],
            )
        },
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


auth_token_obtain_pair = DocumentedTokenObtainPairView.as_view()
auth_token_refresh = DocumentedTokenRefreshView.as_view()
client_frontend_token_obtain_pair = ClientFrontendTokenObtainPairView.as_view()
