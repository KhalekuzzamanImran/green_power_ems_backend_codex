from django.contrib import admin
from django.db.models import Count
from django.urls import reverse
from django.utils.html import format_html

from apps.accounts.models import RoleChoices
from apps.core.admin_utils import format_count_badge, get_om_client_ids, is_admin_user, is_om_user
from apps.devices.models import Device, Topic, TopicData


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    class TopicInline(admin.TabularInline):
        model = Topic
        fields = ("name", "code", "description", "is_active")
        readonly_fields = fields
        extra = 0
        can_delete = False
        show_change_link = True
        verbose_name_plural = "Device states"

        def has_add_permission(self, request, obj=None):
            return False

    list_display = (
        "name",
        "serial_number",
        "device_type",
        "client",
        "topic_inventory",
        "is_active",
    )
    search_fields = ("name", "serial_number", "client__site_name")
    list_filter = ("device_type", "is_active")
    inlines = (TopicInline,)
    list_select_related = ("client",)

    def get_queryset(self, request):
        queryset = super().get_queryset(request).annotate(
            topic_count=Count("topics", distinct=True),
        )
        if is_om_user(request.user):
            return queryset.filter(client_id__in=get_om_client_ids(request.user))
        return queryset

    def has_module_permission(self, request):
        return request.user.is_authenticated and request.user.role in {RoleChoices.ADMIN, RoleChoices.OM}

    def has_view_permission(self, request, obj=None):
        if not self.has_module_permission(request):
            return False
        if obj is None or is_admin_user(request.user):
            return True
        return obj.client_id in set(get_om_client_ids(request.user))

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

    @admin.display(description="Topics")
    def topic_inventory(self, obj):
        tone = "good" if obj.topic_count else "warn"
        return format_count_badge(obj.topic_count, tone=tone)


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "device", "is_active", "view_device_data_link")
    search_fields = ("name", "code", "device__serial_number", "device__client__site_name")
    list_filter = ("is_active",)
    readonly_fields = ("view_device_data_link",)
    fields = ("device", "name", "code", "description", "is_active", "view_device_data_link")

    def get_queryset(self, request):
        queryset = super().get_queryset(request).select_related("device", "device__client")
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
        return is_admin_user(request.user)

    def has_change_permission(self, request, obj=None):
        if is_admin_user(request.user):
            return True
        if obj is None:
            return self.has_module_permission(request)
        return False

    def has_delete_permission(self, request, obj=None):
        return is_admin_user(request.user)

    @admin.display(description="Device data")
    def view_device_data_link(self, obj):
        if not obj or not obj.pk:
            return "-"

        url = reverse("hardened_admin:devices_topicdata_changelist")
        return format_html(
            '<a class="button" href="{}?topic__id__exact={}">View Device data</a>',
            url,
            obj.pk,
        )


@admin.register(TopicData)
class TopicDataAdmin(admin.ModelAdmin):
    list_display = ("topic", "payload", "recorded_at", "created_at")
    search_fields = ("topic__code", "topic__device__serial_number")
    list_filter = ("recorded_at",)

    def get_queryset(self, request):
        queryset = super().get_queryset(request).select_related("topic", "topic__device", "topic__device__client")
        if is_om_user(request.user):
            return queryset.filter(topic__device__client_id__in=get_om_client_ids(request.user))
        return queryset

    def has_module_permission(self, request):
        return request.user.is_authenticated and request.user.role in {RoleChoices.ADMIN, RoleChoices.OM}

    def has_view_permission(self, request, obj=None):
        if not self.has_module_permission(request):
            return False
        if obj is None or is_admin_user(request.user):
            return True
        return obj.topic.device.client_id in set(get_om_client_ids(request.user))

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        if obj is None:
            return self.has_module_permission(request)
        return False

    def has_delete_permission(self, request, obj=None):
        return False
