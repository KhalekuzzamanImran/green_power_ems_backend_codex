from django.contrib import admin

from apps.accounts.models import RoleChoices
from apps.audit_logs.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "target_type", "target_id", "actor", "created_at")
    search_fields = ("target_type", "target_id", "description", "actor__username")
    readonly_fields = (
        "action",
        "target_type",
        "target_id",
        "actor",
        "description",
        "metadata",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_module_permission(self, request):
        return request.user.is_authenticated and request.user.role == RoleChoices.ADMIN

    def has_view_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def has_change_permission(self, request, obj=None):
        if obj is None:
            return self.has_module_permission(request)
        return False

    def has_delete_permission(self, request, obj=None):
        return False
