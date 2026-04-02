from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from apps.access_control.models import UserClientAccess
from apps.accounts.models import RoleChoices, User
from apps.clients.models import Client, ClientType
from apps.dashboards.models import Dashboard, DashboardScope
from apps.devices.models import Device, DeviceType, Topic, TopicData


class DashboardLookupTests(APITestCase):
    def setUp(self):
        self.admin_user = User.objects.create_user(
            username="lookup_admin",
            password="testpass123",
            email="lookup-admin@example.com",
            role=RoleChoices.ADMIN,
        )
        ClientType.objects.get_or_create(code="GRID_TIED", defaults={"name": "Grid-Tied"})
        ClientType.objects.get_or_create(code="INDUSTRY", defaults={"name": "Industry"})
        DashboardScope.objects.get_or_create(code="MAIN", defaults={"name": "Main Dashboard"})
        DashboardScope.objects.get_or_create(code="BOARD", defaults={"name": "Board Dashboard"})
        self.grid_type = ClientType.objects.get(code="GRID_TIED")
        self.industry_type = ClientType.objects.get(code="INDUSTRY")
        self.main_scope = DashboardScope.objects.get(code="MAIN")
        self.board_scope = DashboardScope.objects.get(code="BOARD")
        Dashboard.objects.get_or_create(
            code="GRID_TIED_MAIN",
            defaults={
                "name": "Grid-Tied Main",
                "client_type": self.grid_type,
                "scope": self.main_scope,
                "is_active": True,
            },
        )
        Dashboard.objects.get_or_create(
            code="INDUSTRY_BOARD",
            defaults={
                "name": "Industry Board",
                "client_type": self.industry_type,
                "scope": self.board_scope,
                "is_active": True,
            },
        )
        refresh = RefreshToken.for_user(self.admin_user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")

    def test_client_type_lookup_endpoint(self):
        response = self.client.get("/api/v1/client-types/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        codes = {row["code"] for row in response.data}
        self.assertTrue({"GRID_TIED", "INDUSTRY"}.issubset(codes))

    def test_dashboard_scope_lookup_endpoint(self):
        response = self.client.get("/api/v1/dashboard-scopes/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        codes = {row["code"] for row in response.data}
        self.assertTrue({"MAIN", "BOARD"}.issubset(codes))

    def test_dashboard_list_supports_client_type_and_scope_filters(self):
        response = self.client.get("/api/v1/dashboards/?client_type=GRID_TIED&scope=MAIN")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        codes = [row["code"] for row in response.data]
        self.assertEqual(codes, ["GRID_TIED_MAIN"])

    def test_dashboard_config_endpoint_returns_widget_layout(self):
        client_user = User.objects.create_user(
            username="dashboard_client",
            password="testpass123",
            email="dashboard-client@example.com",
            role=RoleChoices.CLIENT,
        )
        client_obj = Client.objects.create(
            site_name="Grid Client",
            code="GRID_CLIENT",
            client_type=self.grid_type,
            dashboard_scope=self.main_scope,
        )
        UserClientAccess.objects.create(user=client_user, client=client_obj)
        refresh = RefreshToken.for_user(client_user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")

        response = self.client.get("/api/v1/dashboards/config/?dashboard_code=GRID_TIED_MAIN")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["dashboard_code"], "GRID_TIED_MAIN")
        self.assertTrue(len(response.data["widgets"]) > 0)

    def test_dashboard_analytics_endpoint_returns_cards_and_series(self):
        client_user = User.objects.create_user(
            username="dashboard_client_series",
            password="testpass123",
            email="dashboard-client-series@example.com",
            role=RoleChoices.CLIENT,
        )
        client_obj = Client.objects.create(
            site_name="Analytics Client",
            code="ANALYTICS_CLIENT",
            client_type=self.grid_type,
            dashboard_scope=self.main_scope,
        )
        UserClientAccess.objects.create(user=client_user, client=client_obj)
        device = Device.objects.create(
            client=client_obj,
            name="Analytics Device",
            serial_number="ANALYTICS-001",
            device_type=DeviceType.SOLAR,
        )
        topic = Topic.objects.create(device=device, name="Realtime Power", code="mqtt_rt_data")
        TopicData.objects.create(topic=topic, payload={"value": 10.2, "unit": "kW"}, recorded_at="2026-04-01T10:00:00Z")
        TopicData.objects.create(topic=topic, payload={"value": 11.4, "unit": "kW"}, recorded_at="2026-04-01T10:05:00Z")
        refresh = RefreshToken.for_user(client_user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")

        response = self.client.get(
            f"/api/v1/dashboards/analytics/?client_id={client_obj.id}&dashboard_code=GRID_TIED_MAIN"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["cards"]["device_count"], 1)
        self.assertTrue(len(response.data["series"]) >= 1)

    def test_dashboard_frontend_endpoints_reject_non_client_users(self):
        refresh = RefreshToken.for_user(self.admin_user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")

        config_response = self.client.get("/api/v1/dashboards/config/?dashboard_code=GRID_TIED_MAIN")
        analytics_response = self.client.get("/api/v1/dashboards/analytics/")

        self.assertEqual(config_response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(analytics_response.status_code, status.HTTP_403_FORBIDDEN)
