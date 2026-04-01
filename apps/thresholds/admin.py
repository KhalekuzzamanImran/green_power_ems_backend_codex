from django.contrib import admin

from apps.accounts.models import RoleChoices
from apps.core.admin_utils import get_om_client_ids, is_admin_user, is_om_user
from apps.thresholds.models import DeviceThreshold


@admin.register(DeviceThreshold)
class DeviceThresholdAdmin(admin.ModelAdmin):
    list_display = ("device", "key", "value", "unit", "updated_by")
    search_fields = ("device__serial_number", "key")
    list_select_related = ("device", "device__client", "updated_by")

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if is_om_user(request.user):
            return queryset.filter(device__client_id__in=get_om_client_ids(request.user))
        return queryset

    def has_module_permission(self, request):
        return request.user.is_authenticated and request.user.role in {RoleChoices.ADMIN, RoleChoices.OM}

    def has_view_permission(self, request, obj=None):
        if not self.has_module_permission(request):
            return False
        if obj is None or is_admin_user(request.user):
            return True
        return obj.device.client_id in set(get_om_client_ids(request.user))

    def has_add_permission(self, request):
        return request.user.is_authenticated and request.user.role in {RoleChoices.ADMIN, RoleChoices.OM}

    def has_change_permission(self, request, obj=None):
        if is_admin_user(request.user):
            return True
        if obj is None:
            return self.has_module_permission(request)
        return obj.device.client_id in set(get_om_client_ids(request.user))

    def has_delete_permission(self, request, obj=None):
        if is_admin_user(request.user):
            return True
        if obj is None:
            return False
        return obj.device.client_id in set(get_om_client_ids(request.user))
