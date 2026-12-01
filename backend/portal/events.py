"""
Phase 6: Central Domain-Event Layer (Rule 8 & FRD 5.2).

Every domain event creates one in-portal Notification and one EmailLog + SMTP email
per unique recipient from the same deterministic `event_id`, guaranteed de-duplicated.
"""
from .services import send_notification_and_email


class DomainEventType:
    """Canonical FRD 5.2 notification trigger registry."""
    INTERN_REGISTERED = 'INTERN_REGISTERED'
    MENTOR_ASSIGNED = 'MENTOR_ASSIGNED'
    MENTOR_REASSIGNED = 'MENTOR_REASSIGNED'
    PROJECT_ASSIGNED = 'PROJECT_ASSIGNED'
    PROJECT_SUBMITTED = 'PROJECT_SUBMITTED'
    PROJECT_RESUBMITTED = 'PROJECT_RESUBMITTED'
    EVALUATION_COMPLETED = 'EVALUATION_COMPLETED'
    REVISION_REQUIRED = 'REVISION_REQUIRED'
    EXTENSION_REQUESTED = 'EXTENSION_REQUESTED'
    EXTENSION_APPROVED = 'EXTENSION_APPROVED'
    EXTENSION_REJECTED = 'EXTENSION_REJECTED'
    PRESENTATION_SCHEDULED = 'PRESENTATION_SCHEDULED'
    PRESENTATION_RESCHEDULED = 'PRESENTATION_RESCHEDULED'
    PRESENTATION_CANCELLED = 'PRESENTATION_CANCELLED'
    MENTOR_NOTE_ADDED = 'MENTOR_NOTE_ADDED'
    DEADLINE_REMINDER = 'DEADLINE_REMINDER'
    ASSIGNMENT_OVERDUE = 'ASSIGNMENT_OVERDUE'
    INTERNSHIP_COMPLETED = 'INTERNSHIP_COMPLETED'
    CERTIFICATE_REQUESTED = 'CERTIFICATE_REQUESTED'
    CERTIFICATE_APPROVED = 'CERTIFICATE_APPROVED'
    CERTIFICATE_REJECTED = 'CERTIFICATE_REJECTED'


# Map domain event types to UI notification_type categories
EVENT_NOTIFICATION_CATEGORIES = {
    DomainEventType.INTERN_REGISTERED: 'REGISTRATION',
    DomainEventType.MENTOR_ASSIGNED: 'MENTOR_ASSIGNED',
    DomainEventType.MENTOR_REASSIGNED: 'MENTOR_ASSIGNED',
    DomainEventType.PROJECT_ASSIGNED: 'PROJECT_ASSIGNED',
    DomainEventType.PROJECT_SUBMITTED: 'SUBMISSION',
    DomainEventType.PROJECT_RESUBMITTED: 'SUBMISSION',
    DomainEventType.EVALUATION_COMPLETED: 'EVALUATION',
    DomainEventType.REVISION_REQUIRED: 'EVALUATION',
    DomainEventType.EXTENSION_REQUESTED: 'EXTENSION_REQUEST',
    DomainEventType.EXTENSION_APPROVED: 'EXTENSION_RESPONSE',
    DomainEventType.EXTENSION_REJECTED: 'EXTENSION_RESPONSE',
    DomainEventType.PRESENTATION_SCHEDULED: 'PRESENTATION',
    DomainEventType.PRESENTATION_RESCHEDULED: 'PRESENTATION',
    DomainEventType.PRESENTATION_CANCELLED: 'PRESENTATION',
    DomainEventType.MENTOR_NOTE_ADDED: 'MENTOR_NOTE',
    DomainEventType.DEADLINE_REMINDER: 'DEADLINE_REMINDER',
    DomainEventType.ASSIGNMENT_OVERDUE: 'DEADLINE_OVERDUE',
    DomainEventType.INTERNSHIP_COMPLETED: 'CERTIFICATE_STATUS',
    DomainEventType.CERTIFICATE_REQUESTED: 'CERTIFICATE_STATUS',
    DomainEventType.CERTIFICATE_APPROVED: 'CERTIFICATE_STATUS',
    DomainEventType.CERTIFICATE_REJECTED: 'CERTIFICATE_STATUS',
}


def build_event_id(event_type, entity_id='', dedup_key=''):
    """Builds a deterministic event_id for de-duplicating Notification + EmailLog."""
    parts = [str(event_type or 'GENERAL').lower()]
    if entity_id not in (None, ''):
        parts.append(str(entity_id))
    if dedup_key not in (None, ''):
        parts.append(str(dedup_key))
    return ':'.join(parts)[:150]


def dispatch_domain_event(
    event_type,
    *,
    recipients,
    title,
    message,
    entity_id='',
    dedup_key='',
    link='',
    notification_type=None,
):
    """
    Central Rule 8 event dispatcher:
    - Accepts a single User or iterable of Users in `recipients`.
    - Deduplicates recipients in-memory and enforces DB-level idempotency per `(event_id, recipient)`.
    - Returns dict with `event_id`, `created_notifications`, and `skipped_duplicates`.
    """
    if recipients is None:
        recipient_list = []
    elif hasattr(recipients, '__iter__') and not isinstance(recipients, (str, bytes)):
        recipient_list = list(recipients)
    else:
        recipient_list = [recipients]

    # Deduplicate user objects by primary key while preserving order
    unique_users = []
    seen_ids = set()
    for user in recipient_list:
        if user is None or not getattr(user, 'id', None):
            continue
        if user.id in seen_ids:
            continue
        seen_ids.add(user.id)
        unique_users.append(user)

    resolved_event_id = build_event_id(event_type, entity_id=entity_id, dedup_key=dedup_key)
    resolved_type = notification_type or EVENT_NOTIFICATION_CATEGORIES.get(event_type, str(event_type))

    created = []
    skipped = 0
    for user in unique_users:
        notif, was_created = send_notification_and_email(
            recipient=user,
            title=title,
            message=message,
            notification_type=resolved_type,
            link=link,
            event_id=resolved_event_id,
            return_created_flag=True,
        )
        if was_created:
            created.append(notif)
        else:
            skipped += 1

    return {
        'event_id': resolved_event_id,
        'created_count': len(created),
        'skipped_duplicates': skipped,
        'notifications': created,
    }
