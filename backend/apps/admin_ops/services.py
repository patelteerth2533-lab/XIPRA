from .models import ActivityLog


def log_activity(
    *,
    user=None,
    actor=None,
    event_type: str,
    entity_type: str = "",
    entity_id: str = "",
    ip_address: str | None = None,
    user_agent: str = "",
    metadata: dict | None = None,
) -> ActivityLog:
    return ActivityLog.objects.create(
        user=user,
        actor=actor or user,
        event_type=event_type,
        entity_type=entity_type,
        entity_id=entity_id,
        ip_address=ip_address,
        user_agent=user_agent[:500] if user_agent else "",
        metadata_json=metadata or {},
    )
