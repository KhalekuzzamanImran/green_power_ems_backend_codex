from datetime import timedelta

from django.db.models import Count, Max
from django.utils import timezone
from django.utils.html import format_html

from apps.access_control.models import OMClientAccess
from apps.accounts.models import RoleChoices


def is_admin_user(user):
    return getattr(user, "role", None) == RoleChoices.ADMIN


def is_om_user(user):
    return getattr(user, "role", None) == RoleChoices.OM


def get_om_client_ids(user):
    if not is_om_user(user):
        return []
    return list(OMClientAccess.objects.filter(om_user=user).values_list("client_id", flat=True))


def format_count_badge(value, tone="neutral"):
    tones = {
        "neutral": ("#d9e2f3", "#143a66"),
        "good": ("#d8f3dc", "#1b4332"),
        "warn": ("#ffe8cc", "#9c4a00"),
        "danger": ("#fde2e4", "#9d0208"),
    }
    background, foreground = tones[tone]
    return format_html(
        '<span style="display:inline-block;padding:2px 10px;border-radius:999px;'
        'background:{};color:{};font-weight:600;">{}</span>',
        background,
        foreground,
        value,
    )


def format_freshness_badge(recorded_at):
    if not recorded_at:
        label = "No Data"
        background = "#fde2e4"
        foreground = "#9d0208"
    else:
        delta = timezone.now() - recorded_at
        if delta <= timedelta(hours=1):
            label = "Live"
            background = "#d8f3dc"
            foreground = "#1b4332"
        elif delta <= timedelta(hours=6):
            label = "Recent"
            background = "#ffe8cc"
            foreground = "#9c4a00"
        else:
            label = "Stale"
            background = "#fde2e4"
            foreground = "#9d0208"

    return format_html(
        '<span style="display:inline-block;padding:2px 10px;border-radius:999px;'
        'background:{};color:{};font-weight:600;">{}</span>',
        background,
        foreground,
        label,
    )


def with_operational_annotations(queryset, client_path="client"):
    return queryset.annotate(
        latest_data_at=Max("topics__data_points__recorded_at"),
        topic_count=Count("topics", distinct=True),
        threshold_count=Count("thresholds", distinct=True),
        client_device_count=Count(f"{client_path}__devices", distinct=True),
    )
