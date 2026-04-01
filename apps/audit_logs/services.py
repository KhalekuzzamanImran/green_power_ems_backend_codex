from apps.audit_logs.models import AuditLog


def write_audit_log(*, actor=None, action, target, description="", metadata=None):
    target_type = target.__class__.__name__
    target_id = getattr(target, "pk", None)

    AuditLog.objects.create(
        actor=actor,
        action=action,
        target_type=target_type,
        target_id=str(target_id) if target_id is not None else "",
        description=description,
        metadata=metadata or {},
    )
