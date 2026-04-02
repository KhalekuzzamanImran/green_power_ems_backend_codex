from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.access_control.models import OMClientAccess, UserClientAccess
from apps.accounts.models import RoleChoices, User
from apps.audit_logs.models import AuditAction, AuditLog
from apps.clients.models import Client, ClientType
from apps.dashboards.models import DashboardScope
from apps.devices.models import Device, Topic, TopicData
from apps.thresholds.models import DeviceThreshold


class IntegrationSeedCommandTests(TestCase):
    def test_seed_integration_data_creates_frontend_ready_records(self):
        stdout = StringIO()

        call_command("seed_integration_data", password="SeedPass123!", stdout=stdout)

        self.assertTrue(User.objects.filter(username="admin_demo").exists())
        self.assertTrue(User.objects.filter(username="om_demo").exists())
        self.assertTrue(User.objects.filter(username="client_grid_management").exists())
        self.assertTrue(ClientType.objects.filter(code="GRID_TIED").exists())
        self.assertTrue(DashboardScope.objects.filter(code="MANAGEMENT").exists())
        self.assertTrue(Client.objects.filter(code="GRID_SITE_ALPHA").exists())
        self.assertTrue(Client.objects.filter(code="GRID_SITE_ALPHA", dashboard_scope__code="MANAGEMENT").exists())
        self.assertTrue(UserClientAccess.objects.filter(user__username="client_grid_management").exists())
        self.assertTrue(OMClientAccess.objects.filter(om_user__username="om_demo").count() >= 2)
        self.assertTrue(Device.objects.filter(serial_number="GRID-INV-001").exists())
        self.assertTrue(Topic.objects.filter(code="grid.alpha.inverter.status").exists())
        self.assertTrue(Topic.objects.filter(code="mqtt_rt_data").exists())
        self.assertTrue(Topic.objects.filter(code="mqtt_eny_now").exists())
        self.assertTrue(Topic.objects.filter(code="mqtt_day_data").exists())
        self.assertTrue(Topic.objects.filter(code="mqtt_frz_data").exists())
        self.assertTrue(TopicData.objects.filter(topic__code="mqtt_rt_data").exists())
        self.assertGreaterEqual(TopicData.objects.count(), 120)
        self.assertEqual(TopicData.objects.filter(topic__code="mqtt_rt_data").count(), 18)


class HardenedAdminDashboardTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_user(
            username="admin_dashboard",
            password="testpass123",
            email="admin-dashboard@example.com",
            role=RoleChoices.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        self.om_user = User.objects.create_user(
            username="om_dashboard",
            password="testpass123",
            email="om-dashboard@example.com",
            role=RoleChoices.OM,
            is_staff=True,
        )
        self.client_type, _ = ClientType.objects.get_or_create(code="GRID_TIED", defaults={"name": "Grid-Tied"})
        self.scope, _ = DashboardScope.objects.get_or_create(code="MAIN", defaults={"name": "Main Dashboard"})
        self.client_allowed = Client.objects.create(
            site_name="Allowed Portfolio",
            code="ALLOWED_PORTFOLIO",
            client_type=self.client_type,
            dashboard_scope=self.scope,
        )
        self.client_blocked = Client.objects.create(
            site_name="Blocked Portfolio",
            code="BLOCKED_PORTFOLIO",
            client_type=self.client_type,
            dashboard_scope=self.scope,
        )
        OMClientAccess.objects.create(om_user=self.om_user, client=self.client_allowed)
        self.device_allowed = Device.objects.create(
            client=self.client_allowed,
            name="Allowed Device",
            serial_number="OM-ALLOWED-001",
            device_type="SOLAR",
        )
        topic = Topic.objects.create(
            device=self.device_allowed,
            name="Realtime Power",
            code="om.allowed.realtime.power",
        )
        TopicData.objects.create(topic=topic, payload={"value": 11.3}, recorded_at="2026-04-01T10:00:00Z")
        DeviceThreshold.objects.create(
            device=self.device_allowed,
            key="voltage_max",
            value="230.00",
            unit="V",
            updated_by=self.admin_user,
        )
        AuditLog.objects.create(
            actor=self.admin_user,
            action=AuditAction.CREATE,
            target_type="Client",
            target_id=str(self.client_allowed.id),
            description="Created client",
        )

    def test_admin_homepage_shows_role_specific_dashboard(self):
        self.client.login(username="admin_dashboard", password="testpass123")
        response = self.client.get("/admin/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Administration Overview")
        self.assertContains(response, "Audit Events")
        self.assertContains(response, "Recent Audit Activity")
        self.assertNotContains(response, "updated today")
        self.assertNotContains(response, "Admin Modules")

    def test_om_homepage_shows_operations_dashboard(self):
        self.client.login(username="om_dashboard", password="testpass123")
        response = self.client.get("/admin/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Operations Overview")
        self.assertNotContains(response, "Audit Events")
        self.assertContains(response, "Allowed Portfolio")

    def test_om_cannot_access_user_admin(self):
        self.client.login(username="om_dashboard", password="testpass123")
        response = self.client.get(reverse("hardened_admin:accounts_user_changelist"))

        self.assertEqual(response.status_code, 403)

    def test_om_client_list_is_limited_to_assigned_clients(self):
        self.client.login(username="om_dashboard", password="testpass123")
        response = self.client.get(reverse("hardened_admin:clients_client_changelist"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Allowed Portfolio")
        self.assertNotContains(response, "Blocked Portfolio")
        self.assertContains(response, "Devices")

    def test_api_root_exposes_frontend_entrypoints(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["service"], "Green Power EMS API")
        self.assertIn("dashboard_config", response.json()["entrypoints"])
        self.assertIn("realtime_stream", response.json()["entrypoints"])
        self.assertIn("client_login", response.json()["entrypoints"])
        self.assertIn("client_bootstrap", response.json()["entrypoints"])
