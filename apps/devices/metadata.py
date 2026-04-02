def infer_topic_semantics(topic, latest_payload=None):
    latest_payload = latest_payload or {}
    value = latest_payload.get("value")
    unit = latest_payload.get("unit")

    display_type = "status" if isinstance(value, str) else "metric"
    if "alarm" in topic.code:
        display_type = "alarm"
    elif "status" in topic.code:
        display_type = "status"
    elif any(keyword in topic.code for keyword in ("day", "eny", "rt", "frequency", "soc")):
        display_type = "line_chart"

    return {
        "display_type": display_type,
        "value_key": "value" if "value" in latest_payload else None,
        "unit": unit,
        "sample_payload": latest_payload or None,
    }


def normalize_topic_payload(payload):
    payload = payload or {}
    return {
        "value_key": "value" if "value" in payload else None,
        "value": payload.get("value"),
        "unit": payload.get("unit"),
        "payload": payload,
    }
