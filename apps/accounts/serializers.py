from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.access_control.selectors import get_accessible_clients_for_client_user, get_selected_client
from apps.accounts.models import RoleChoices, User
from apps.audit_logs.models import AuditAction
from apps.audit_logs.services import write_audit_log
from apps.dashboards.models import Dashboard


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "phone",
            "role",
            "is_active",
            "is_staff",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "phone",
            "role",
            "password",
            "is_active",
            "is_staff",
        )
        read_only_fields = ("id",)

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class MeSerializer(serializers.ModelSerializer):
    permissions = serializers.SerializerMethodField()
    client_id = serializers.SerializerMethodField()
    client_type = serializers.SerializerMethodField()
    dashboard_scope = serializers.SerializerMethodField()
    accessible_clients = serializers.SerializerMethodField()
    requires_client_selection = serializers.SerializerMethodField()
    allowed_dashboards = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "role",
            "client_id",
            "client_type",
            "dashboard_scope",
            "accessible_clients",
            "requires_client_selection",
            "permissions",
            "allowed_dashboards",
        )

    def _get_selected_client(self, obj):
        request = self.context.get("request")
        client_id = None
        if request:
            client_id = request.query_params.get("client_id")
        if obj.role != "CLIENT":
            return None
        return get_selected_client(obj, client_id=client_id, require_selection=False)

    @extend_schema_field({"type": "object"})
    def get_permissions(self, obj):
        can_set_threshold = obj.role in {"ADMIN", "OM"}
        can_view_all_clients = obj.role == "ADMIN"
        return {
            "can_manage_users": obj.role == "ADMIN",
            "can_set_threshold": can_set_threshold,
            "can_view_all_clients": can_view_all_clients,
        }

    @extend_schema_field({"type": "string", "nullable": True})
    def get_client_id(self, obj):
        client = self._get_selected_client(obj)
        return str(client.id) if client else None

    @extend_schema_field({"type": "string", "nullable": True})
    def get_client_type(self, obj):
        client = self._get_selected_client(obj)
        return client.client_type.code if client else None

    @extend_schema_field({"type": "string", "nullable": True})
    def get_dashboard_scope(self, obj):
        client = self._get_selected_client(obj)
        return client.dashboard_scope.code if client else None

    @extend_schema_field({"type": "array", "items": {"type": "object"}})
    def get_accessible_clients(self, obj):
        if obj.role != "CLIENT":
            return []
        return [
            {
                "id": str(client.id),
                "site_name": client.site_name,
                "code": client.code,
                "client_type": client.client_type.code,
                "dashboard_scope": client.dashboard_scope.code,
            }
            for client in get_accessible_clients_for_client_user(obj)
        ]

    @extend_schema_field({"type": "boolean"})
    def get_requires_client_selection(self, obj):
        if obj.role != "CLIENT":
            return False
        return get_accessible_clients_for_client_user(obj).count() > 1

    @extend_schema_field({"type": "array", "items": {"type": "string"}})
    def get_allowed_dashboards(self, obj):
        if obj.role == "ADMIN":
            return list(Dashboard.objects.filter(is_active=True).values_list("code", flat=True))
        if obj.role == "OM":
            return list(Dashboard.objects.filter(is_active=True).values_list("code", flat=True))
        client = self._get_selected_client(obj)
        if not client:
            return []
        return list(
            Dashboard.objects.filter(
                is_active=True,
                client_type=client.client_type,
                scope=client.dashboard_scope,
            ).values_list("code", flat=True)
        )


class ClientFrontendMeSerializer(MeSerializer):
    dashboard = serializers.SerializerMethodField()

    class Meta(MeSerializer.Meta):
        fields = (
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "role",
            "client_id",
            "client_type",
            "dashboard_scope",
            "accessible_clients",
            "requires_client_selection",
            "dashboard",
        )

    @extend_schema_field({"type": "object", "nullable": True})
    def get_dashboard(self, obj):
        client = self._get_selected_client(obj)
        if not client:
            return None
        dashboard = Dashboard.objects.filter(
            is_active=True,
            client_type=client.client_type,
            scope=client.dashboard_scope,
        ).first()
        if not dashboard:
            return None
        return {
            "code": dashboard.code,
            "name": dashboard.name,
            "client_type": dashboard.client_type.code,
            "scope": dashboard.scope.code,
        }


class AuditTokenObtainPairSerializer(TokenObtainPairSerializer):
    login_method = "jwt"

    def _write_login_audit(self):
        request = self.context.get("request")
        write_audit_log(
            actor=self.user,
            action=AuditAction.LOGIN,
            target=self.user,
            description=f"User {self.user.username} logged in",
            metadata={
                "login_method": self.login_method,
                "ip_address": request.META.get("REMOTE_ADDR", "") if request else "",
                "user_agent": request.META.get("HTTP_USER_AGENT", "") if request else "",
            },
        )

    def validate(self, attrs):
        data = super().validate(attrs)
        self._write_login_audit()
        return data


class ClientFrontendTokenObtainPairSerializer(AuditTokenObtainPairSerializer):
    username = serializers.CharField(write_only=True, required=False)
    email = serializers.EmailField(write_only=True, required=False)
    login_method = "jwt_client_frontend"
    default_error_messages = {
        "no_active_account": "No active account found with the given credentials.",
        "client_role_required": "Only client users can sign in to the client dashboard.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields[self.username_field].required = False

    def validate(self, attrs):
        email = attrs.pop("email", None)
        username = attrs.get(self.username_field)

        if email and not username:
            user = User.objects.filter(email__iexact=email).only("username").first()
            if not user:
                raise AuthenticationFailed(
                    self.error_messages["no_active_account"],
                    code="no_active_account",
                )
            attrs[self.username_field] = user.username

        if not attrs.get(self.username_field):
            raise AuthenticationFailed(
                self.error_messages["no_active_account"],
                code="no_active_account",
            )

        data = TokenObtainPairSerializer.validate(self, attrs)
        if self.user.role != RoleChoices.CLIENT:
            raise AuthenticationFailed(
                self.error_messages["client_role_required"],
                code="client_role_required",
            )
        self._write_login_audit()
        return data
