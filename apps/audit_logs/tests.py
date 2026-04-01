from django.contrib.admin.sites import AdminSite
from django.test import RequestFactory, TestCase
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import RoleChoices, User
from apps.audit_logs.admin import AuditLogAdmin
from apps.audit_logs.models import AuditAction, AuditLog
from apps.clients.models import Client, ClientType
from apps.dashboards.models import Dashboard, DashboardScope
from apps.devices.models import Device, DeviceType, Topic
from apps.thresholds.models import DeviceThreshold


class AuditLogFlowTests(APITestCase):
    def setUp(self):
        self.admin_user = User.objects.create_user(
            username="audit_admin",
            password="testpass123",
            email="audit-admin@example.com",
            role=RoleChoices.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        self.om_user = User.objects.create_user(
            username="audit_om",
            password="testpass123",
            email="audit-om@example.com",
            role=RoleChoices.OM,
        )
        self.client_type, _ = ClientType.objects.get_or_create(code="GRID_TIED", defaults={"name": "Grid-Tied"})
        self.scope, _ = DashboardScope.objects.get_or_create(code="MAIN", defaults={"name": "Main Dashboard"})
        Dashboard.objects.get_or_create(
            code="GRID_TIED_MAIN",
            defaults={
                "name": "Grid-Tied Main",
                "client_type": self.client_type,
                "scope": self.scope,
            },
        )
        self.client_obj = Client.objects.create(
            site_name="Audit Client",
            code="AUDIT_CLIENT",
            client_type=self.client_type,
            dashboard_scope=self.scope,
        )
        self.device = Device.objects.create(
            client=self.client_obj,
            name="Audit Device",
            serial_number="AUDIT-DEVICE-001",
            device_type=DeviceType.SOLAR,
        )
        self.topic = Topic.objects.create(
            device=self.device,
            name="Realtime Power",
            code="audit.realtime.power",
        )

    def authenticate(self, user):
        refresh = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")

    def test_login_creates_audit_log_entry(self):
        response = self.client.post(
            "/api/v1/auth/login/",
            {"username": self.admin_user.username, "password": "testpass123"},
            format="json",
            REMOTE_ADDR="127.0.0.1",
            HTTP_USER_AGENT="audit-test-agent",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        audit_log = AuditLog.objects.get(action=AuditAction.LOGIN, actor=self.admin_user)
        self.assertEqual(audit_log.target_type, "User")
        self.assertEqual(audit_log.target_id, str(self.admin_user.id))
        self.assertEqual(audit_log.metadata["ip_address"], "127.0.0.1")
        self.assertEqual(audit_log.metadata["user_agent"], "audit-test-agent")
        self.assertEqual(audit_log.metadata["login_method"], "jwt")

    def test_session_login_creates_audit_log_entry(self):
        response = self.client.post(
            "/admin/login/",
            {"username": self.admin_user.username, "password": "testpass123"},
            REMOTE_ADDR="127.0.0.1",
            HTTP_USER_AGENT="audit-admin-agent",
        )

        self.assertEqual(response.status_code, status.HTTP_302_FOUND)
        audit_log = AuditLog.objects.filter(action=AuditAction.LOGIN, actor=self.admin_user).latest("created_at")
        self.assertEqual(audit_log.target_type, "User")
        self.assertEqual(audit_log.metadata["login_method"], "session")
        self.assertEqual(audit_log.metadata["ip_address"], "127.0.0.1")
        self.assertEqual(audit_log.metadata["user_agent"], "audit-admin-agent")

    def test_topic_data_create_writes_audit_log(self):
        self.authenticate(self.admin_user)

        response = self.client.post(
            "/api/v1/topic-data/",
            {
                "topic": str(self.topic.id),
                "payload": {"value": 42.1, "unit": "kW"},
                "recorded_at": "2026-04-01T10:00:00Z",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        audit_log = AuditLog.objects.get(action=AuditAction.CREATE, target_type="TopicData")
        self.assertEqual(audit_log.actor, self.admin_user)
        self.assertEqual(audit_log.metadata["topic_code"], self.topic.code)

    def test_threshold_delete_writes_audit_log(self):
        threshold = DeviceThreshold.objects.create(
            device=self.device,
            key="voltage_max",
            value="230.00",
            unit="V",
            updated_by=self.om_user,
        )
        self.authenticate(self.admin_user)

        response = self.client.delete(f"/api/v1/thresholds/{threshold.id}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        audit_log = AuditLog.objects.get(action=AuditAction.DELETE, target_type="DeviceThreshold")
        self.assertEqual(audit_log.actor, self.admin_user)
        self.assertEqual(audit_log.metadata["key"], "voltage_max")

    def test_audit_log_list_supports_action_filter(self):
        AuditLog.objects.create(
            actor=self.admin_user,
            action=AuditAction.CREATE,
            target_type="Device",
            target_id=str(self.device.id),
            description="Created device",
        )
        AuditLog.objects.create(
            actor=self.admin_user,
            action=AuditAction.LOGIN,
            target_type="User",
            target_id=str(self.admin_user.id),
            description="User logged in",
        )
        self.authenticate(self.admin_user)

        response = self.client.get("/api/v1/audit-logs/?action=LOGIN")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["action"], AuditAction.LOGIN)


class AuditLogAdminTests(TestCase):
    def test_audit_log_admin_is_read_only(self):
        admin_user = User.objects.create_user(
            username="audit_admin_site",
            password="testpass123",
            email="audit-admin-site@example.com",
            role=RoleChoices.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        audit_log = AuditLog.objects.create(
            actor=admin_user,
            action=AuditAction.LOGIN,
            target_type="User",
            target_id=str(admin_user.id),
            description="User logged in",
        )

        admin_instance = AuditLogAdmin(AuditLog, AdminSite())
        request = RequestFactory().get("/admin/audit_logs/auditlog/")
        request.user = admin_user

        self.assertFalse(admin_instance.has_add_permission(request))
        self.assertTrue(admin_instance.has_change_permission(request))
        self.assertFalse(admin_instance.has_change_permission(request, audit_log))
        self.assertFalse(admin_instance.has_delete_permission(request, audit_log))
