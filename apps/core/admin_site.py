from django.contrib import admin
from django.contrib.admin.forms import AdminAuthenticationForm
from django.core.exceptions import ValidationError
from django.db.models import Count, Max
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import RoleChoices
from apps.audit_logs.models import AuditLog
from apps.clients.models import Client
from apps.core.admin_utils import get_om_client_ids, is_admin_user, is_om_user
from apps.devices.models import Device, TopicData


class HardenedAdminAuthenticationForm(AdminAuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if getattr(user, "role", None) == RoleChoices.CLIENT:
            raise ValidationError(
                _("Client users are not allowed to access the admin site."),
                code="invalid_login",
            )


class HardenedAdminSite(admin.AdminSite):
    site_header = "Green Power EMS Administration"
    site_title = "Green Power EMS Admin"
    index_title = "Administration"
    login_form = HardenedAdminAuthenticationForm
    index_template = "admin/green_power_index.html"

    def has_permission(self, request):
        user = request.user
        return (
            user.is_active
            and user.is_staff
            and getattr(user, "role", None) in {RoleChoices.ADMIN, RoleChoices.OM}
        )

    def index(self, request, extra_context=None):
        extra_context = extra_context or {}
        app_list = self.get_app_list(request)
        extra_context.update(self._build_dashboard_context(request))
        return TemplateResponse(
            request,
            self.index_template,
            {
                **self.each_context(request),
                "title": self.index_title,
                "app_list": app_list,
                **extra_context,
            },
        )

    def _build_dashboard_context(self, request):
        user = request.user
        if is_admin_user(user):
            client_queryset = Client.objects.all()
            device_queryset = Device.objects.select_related("client").all()
            topic_data_queryset = TopicData.objects.select_related("topic", "topic__device").all()
            audit_queryset = AuditLog.objects.select_related("actor").all()
            recent_logs = audit_queryset[:6]
            audience_label = "Administration Overview"
        elif is_om_user(user):
            client_ids = get_om_client_ids(user)
            client_queryset = Client.objects.filter(id__in=client_ids)
            device_queryset = Device.objects.select_related("client").filter(client_id__in=client_ids)
            topic_data_queryset = TopicData.objects.select_related("topic", "topic__device").filter(
                topic__device__client_id__in=client_ids
            )
            recent_logs = []
            audience_label = "Operations Overview"
        else:
            client_queryset = Client.objects.none()
            device_queryset = Device.objects.none()
            topic_data_queryset = TopicData.objects.none()
            recent_logs = []
            audience_label = "Administration"

        latest_topic_data = topic_data_queryset.order_by("-recorded_at")[:6]
        active_device_count = device_queryset.filter(is_active=True).count()

        cards = [
            {
                "label": "Clients In Scope",
                "value": client_queryset.count(),
                "hint": "Accessible client portfolios",
                "url": reverse("hardened_admin:clients_client_changelist"),
            },
            {
                "label": "Active Devices",
                "value": active_device_count,
                "hint": "Currently active monitored assets",
                "url": reverse("hardened_admin:devices_device_changelist"),
            },
            {
                "label": "Telemetry Today",
                "value": topic_data_queryset.filter(recorded_at__date=timezone.localdate()).count(),
                "hint": "Data points recorded today",
                "url": reverse("hardened_admin:devices_topicdata_changelist"),
            },
        ]

        if is_admin_user(user):
            cards.append(
                {
                    "label": "Audit Events",
                    "value": AuditLog.objects.count(),
                    "hint": "Platform-wide activity trail",
                    "url": reverse("hardened_admin:audit_logs_auditlog_changelist"),
                }
            )

        client_health = list(
            client_queryset.annotate(
                device_count=Count("devices", distinct=True),
                latest_data_at=Max("devices__topics__data_points__recorded_at"),
            )
            .order_by("site_name")
            .values("site_name", "code", "device_count", "latest_data_at")[:6]
        )

        return {
            "dashboard_title": audience_label,
            "dashboard_cards": cards,
            "latest_topic_data": latest_topic_data,
            "recent_logs": recent_logs,
            "client_health_rows": client_health,
        }


admin.autodiscover()
hardened_admin_site = HardenedAdminSite(name="hardened_admin")

for model, model_admin in admin.site._registry.items():
    hardened_admin_site.register(model, model_admin.__class__)
