from django.contrib import admin

from apps.accounts.models import RoleChoices
from apps.dashboards.models import Dashboard, DashboardScope


@admin.register(DashboardScope)
class DashboardScopeAdmin(admin.ModelAdmin):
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


@admin.register(Dashboard)
class DashboardAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "client_type", "scope", "is_active")
    search_fields = ("name", "code")
    list_filter = ("client_type", "scope", "is_active")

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
