from collections import defaultdict

from apps.dashboards.models import Dashboard
from apps.devices.metadata import infer_topic_semantics, normalize_topic_payload
from apps.devices.models import Topic, TopicData


DASHBOARD_WIDGETS = {
    "GRID_TIED_MANAGEMENT": [
        {
            "key": "power_overview",
            "title": "Realtime Power",
            "type": "stat",
            "topic_codes": ["mqtt_rt_data"],
            "value_key": "value",
        },
        {
            "key": "energy_now",
            "title": "Energy Now",
            "type": "stat",
            "topic_codes": ["mqtt_eny_now"],
            "value_key": "value",
        },
        {
            "key": "day_generation",
            "title": "Daily Generation",
            "type": "line_chart",
            "topic_codes": ["mqtt_day_data"],
            "value_key": "value",
        },
        {
            "key": "frozen_generation",
            "title": "Frozen Snapshot",
            "type": "line_chart",
            "topic_codes": ["mqtt_frz_data"],
            "value_key": "value",
        },
    ],
    "GRID_TIED_MAIN": [
        {
            "key": "realtime_power",
            "title": "Realtime Power",
            "type": "line_chart",
            "topic_codes": ["mqtt_rt_data"],
            "value_key": "value",
        },
        {
            "key": "inverter_health",
            "title": "Inverter Health",
            "type": "status",
            "topic_codes": ["grid.alpha.inverter.status", "grid.alpha.inverter.alarm"],
            "value_key": "value",
        },
    ],
    "INDUSTRY_BOARD": [
        {
            "key": "board_frequency",
            "title": "Grid Frequency",
            "type": "line_chart",
            "topic_codes": ["industry.beta.meter.frequency"],
            "value_key": "value",
        }
    ],
}


def build_dashboard_config(dashboard_code, *, client=None):
    widgets = DASHBOARD_WIDGETS.get(dashboard_code, [])
    return {
        "dashboard_code": dashboard_code,
        "client": {
            "id": str(client.id),
            "site_name": client.site_name,
            "code": client.code,
            "client_type": client.client_type.code,
            "dashboard_scope": client.dashboard_scope.code,
        }
        if client
        else None,
        "layout": "grid",
        "widgets": widgets,
    }


def get_topic_codes_for_dashboard(dashboard_code):
    topic_codes = []
    for widget in DASHBOARD_WIDGETS.get(dashboard_code, []):
        topic_codes.extend(widget.get("topic_codes", []))
    return list(dict.fromkeys(topic_codes))


def group_widget_topics(dashboard_code):
    grouped = defaultdict(list)
    for widget in DASHBOARD_WIDGETS.get(dashboard_code, []):
        for topic_code in widget.get("topic_codes", []):
            grouped[widget["key"]].append(topic_code)
    return dict(grouped)


def resolve_dashboard_for_client(client, dashboard_code=None):
    queryset = Dashboard.objects.filter(
        is_active=True,
        client_type=client.client_type,
        scope=client.dashboard_scope,
    ).order_by("name")
    if dashboard_code:
        return queryset.filter(code=dashboard_code).first()
    return queryset.first()


def _serialize_topic_series(topic):
    rows = list(TopicData.objects.filter(topic=topic).order_by("-recorded_at")[:12])
    latest_point = rows[0] if rows else None
    return {
        "topic_code": topic.code,
        "topic_name": topic.name,
        "topic_metadata": infer_topic_semantics(topic, latest_point.payload if latest_point else None),
        "points": [
            {
                "recorded_at": row.recorded_at.isoformat(),
                "payload": row.payload,
                "normalized_payload": normalize_topic_payload(row.payload),
            }
            for row in reversed(rows)
        ],
        "latest_payload": latest_point.payload if latest_point else None,
        "latest_normalized_payload": normalize_topic_payload(latest_point.payload if latest_point else None),
    }


def build_dashboard_analytics(client, dashboard_code):
    topic_codes = get_topic_codes_for_dashboard(dashboard_code)
    topics = Topic.objects.filter(device__client=client, is_active=True).order_by("code")
    if topic_codes:
        topics = topics.filter(code__in=topic_codes)

    tracked_topics = list(topics)
    cards = {
        "device_count": client.devices.count(),
        "active_topic_count": len(tracked_topics),
        "data_point_count": TopicData.objects.filter(topic__in=tracked_topics).count(),
        "tracked_topic_codes": [topic.code for topic in tracked_topics],
    }
    return {
        "cards": cards,
        "series": [_serialize_topic_series(topic) for topic in tracked_topics],
    }


def build_first_widget_dataset(client, dashboard_code):
    widgets = DASHBOARD_WIDGETS.get(dashboard_code, [])
    if not widgets:
        return None

    first_widget = widgets[0]
    topic_codes = first_widget.get("topic_codes", [])
    topics = Topic.objects.filter(
        device__client=client,
        is_active=True,
        code__in=topic_codes,
    ).order_by("code")

    return {
        "widget": first_widget,
        "topics": [_serialize_topic_series(topic) for topic in topics],
    }
