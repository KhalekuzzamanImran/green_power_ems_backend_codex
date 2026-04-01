from django.contrib import admin
from django.db.models import Count
from django.http import JsonResponse
from django.urls import path, reverse

from apps.access_control.models import OMClientAccess
from apps.accounts.models import RoleChoices
from apps.clients.forms import ClientAdminForm, get_dashboard_scope_queryset
from apps.clients.models import Client, ClientType
from apps.core.admin_utils import format_count_badge, get_om_client_ids, is_admin_user, is_om_user
from apps.devices.models import Device


@admin.register(ClientType)
class ClientTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "is_active")
    search_fields = ("name", "code")
    list_filter = ("is_active",)

    def has_module_permission(self, request):
        return request.user.is_authenticated and request.user.role == RoleChoices.ADMIN

    def has_view_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def has_add_permission(self, request):
        return self.has_module_permission(request)

    def has_change_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def has_delete_permission(self, request, obj=None):
        return self.has_module_permission(request)


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    form = ClientAdminForm
    list_display = (
        "site_name",
        "code",
        "client_type",
        "dashboard_scope",
        "device_inventory",
        "is_active",
    )
    search_fields = ("site_name", "code", "client_type__name", "dashboard_scope__name")
    list_filter = ("client_type", "dashboard_scope", "is_active")
    list_select_related = ("client_type", "dashboard_scope")

    class Media:
        js = ("clients/js/client_admin.js",)

    class DeviceInline(admin.TabularInline):
        model = Device
        fields = ("name", "serial_number", "device_type", "installed_at", "is_active")
        readonly_fields = fields
        extra = 0
        can_delete = False
        show_change_link = True
        verbose_name_plural = "Installed devices"

        def has_add_permission(self, request, obj=None):
            return False

    inlines = (DeviceInline,)

    def get_queryset(self, request):
        queryset = super().get_queryset(request).annotate(
            device_count=Count("devices", distinct=True),
        )
        if is_om_user(request.user):
            return queryset.filter(id__in=get_om_client_ids(request.user))
        return queryset

    def has_module_permission(self, request):
        return request.user.is_authenticated and request.user.role in {RoleChoices.ADMIN, RoleChoices.OM}

    def has_view_permission(self, request, obj=None):
        if not self.has_module_permission(request):
            return False
        if obj is None or is_admin_user(request.user):
            return True
        return OMClientAccess.objects.filter(om_user=request.user, client=obj).exists()

    def has_add_permission(self, request):
        return is_admin_user(request.user)

    def has_change_permission(self, request, obj=None):
        if is_admin_user(request.user):
            return True
        if obj is None:
            return self.has_module_permission(request)
        return False

    def has_delete_permission(self, request, obj=None):
        return is_admin_user(request.user)

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        form.base_fields["dashboard_scope"].widget.attrs["data-scope-options-url"] = reverse(
            f"{self.admin_site.name}:clients_client_dashboard_scope_options"
        )
        return form

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "dashboard-scope-options/",
                self.admin_site.admin_view(self.dashboard_scope_options_view),
                name="clients_client_dashboard_scope_options",
            ),
        ]
        return custom_urls + urls

    def dashboard_scope_options_view(self, request):
        client_type_id = request.GET.get("client_type_id")
        results = [
            {"id": str(scope.id), "name": scope.name}
            for scope in get_dashboard_scope_queryset(client_type_id)
        ]
        return JsonResponse({"results": results})

    @admin.display(description="Devices")
    def device_inventory(self, obj):
        tone = "good" if obj.device_count else "warn"
        return format_count_badge(obj.device_count, tone=tone)
