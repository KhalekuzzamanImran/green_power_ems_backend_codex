from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from apps.audit_logs.models import AuditAction
from apps.audit_logs.services import write_audit_log


@receiver(user_logged_in)
def write_session_login_audit(sender, request, user, **kwargs):
    write_audit_log(
        actor=user,
        action=AuditAction.LOGIN,
        target=user,
        description=f"User {user.username} logged in",
        metadata={
            "login_method": "session",
            "ip_address": request.META.get("REMOTE_ADDR", "") if request else "",
            "user_agent": request.META.get("HTTP_USER_AGENT", "") if request else "",
        },
    )
