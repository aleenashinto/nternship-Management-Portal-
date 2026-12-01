"""
Phase 6: Celery background tasks for daily 09:00 AM deadline reminders
(configurable timezone, default Asia/Kolkata) and overdue sweeps.
"""
try:
    from celery import shared_task
except ImportError:
    def shared_task(*args, **kwargs):
        def decorator(fn):
            return fn
        return decorator

from datetime import timedelta
from zoneinfo import ZoneInfo
from django.conf import settings
from django.utils import timezone
from .models import ProjectAssignment, ProjectAssignmentStatus
from .events import DomainEventType, dispatch_domain_event


def get_portal_today(tz_name=None):
    """Returns today's calendar date in the configured portal timezone (default: Asia/Kolkata)."""
    resolved_tz_name = tz_name or getattr(settings, "PORTAL_TIMEZONE", "Asia/Kolkata")
    try:
        tz = ZoneInfo(resolved_tz_name)
    except Exception:
        tz = timezone.get_current_timezone()
    return timezone.now().astimezone(tz).date(), resolved_tz_name


@shared_task(name="portal.tasks.send_daily_deadline_reminders")
def send_daily_deadline_reminders(reference_date=None, tz_name=None):
    """
    Runs daily at 09:00 AM in `settings.PORTAL_TIMEZONE` (default `Asia/Kolkata`):
    1. Marks past-due active assignments OVERDUE and notifies intern + mentor (de-duplicated).
    2. Sends a 1-day-before-due reminder using each assignment's CURRENT approved `due_date`
       (including any approved extension), de-duplicated per `(assignment.id, due_date)`.
    """
    if reference_date is not None:
        today = reference_date
        resolved_tz = tz_name or getattr(settings, "PORTAL_TIMEZONE", "Asia/Kolkata")
    else:
        today, resolved_tz = get_portal_today(tz_name=tz_name)

    tomorrow = today + timedelta(days=1)

    # 1. Mark past-due active assignments OVERDUE and notify intern + mentor (de-duplicated)
    overdue_candidates = list(
        ProjectAssignment.objects.filter(due_date__lt=today)
        .exclude(
            status__in=[
                ProjectAssignmentStatus.COMPLETED,
                ProjectAssignmentStatus.SUBMITTED,
                ProjectAssignmentStatus.UNDER_REVIEW,
                ProjectAssignmentStatus.RESUBMITTED,
            ]
        )
        .select_related("intern", "mentor", "project")
    )
    overdue_notified = 0
    for assignment in overdue_candidates:
        if assignment.status != ProjectAssignmentStatus.OVERDUE:
            assignment.status = ProjectAssignmentStatus.OVERDUE
            assignment.save(update_fields=["status", "updated_at"])
        ev = dispatch_domain_event(
            DomainEventType.ASSIGNMENT_OVERDUE,
            entity_id=f"assignment:{assignment.id}",
            dedup_key=assignment.due_date.isoformat(),
            recipients=[assignment.intern, assignment.mentor],
            title=f"Project Overdue: '{assignment.project.title}'",
            message=(
                f"Project '{assignment.project.title}' (due {assignment.due_date}) is now overdue. "
                f"Please submit deliverables or coordinate an extension immediately."
            ),
            link="/intern/projects",
        )
        overdue_notified += ev["created_count"]

    # 2. Send 09:00 AM reminder for active assignments due tomorrow (using CURRENT approved due_date)
    due_tomorrow = ProjectAssignment.objects.filter(
        due_date=tomorrow,
        status__in=[
            ProjectAssignmentStatus.ASSIGNED,
            ProjectAssignmentStatus.IN_PROGRESS,
            ProjectAssignmentStatus.REVISION_REQUIRED,
        ],
    ).select_related("intern", "project")

    sent = 0
    skipped = 0
    for assignment in due_tomorrow:
        ev = dispatch_domain_event(
            DomainEventType.DEADLINE_REMINDER,
            entity_id=f"assignment:{assignment.id}",
            dedup_key=assignment.due_date.isoformat(),
            recipients=[assignment.intern],
            title=f"Reminder: '{assignment.project.title}' is due tomorrow ({assignment.due_date})",
            message=(
                f"Hello {assignment.intern.get_full_name() or assignment.intern.username},\n"
                f"This is your automated 09:00 AM ({resolved_tz}) reminder that your project "
                f"'{assignment.project.title}' is due tomorrow ({assignment.due_date})."
            ),
            link="/intern/projects",
        )
        sent += ev["created_count"]
        skipped += ev["skipped_duplicates"]

    return {
        "timezone": resolved_tz,
        "today": str(today),
        "due_date": str(tomorrow),
        "checked": due_tomorrow.count(),
        "sent": sent,
        "skipped_duplicates": skipped,
        "overdue_marked": len(overdue_candidates),
        "overdue_notified": overdue_notified,
    }


@shared_task(name="portal.tasks.flag_or_autoclose_forgotten_attendance_sessions")
def flag_or_autoclose_forgotten_attendance_sessions(
    reference_time=None,
    max_open_hours=None,
    auto_close=None,
):
    """
    Phase 7: Detects open attendance sessions (`punch_out_time IS NULL`) that exceeded
    `ATTENDANCE_MAX_OPEN_SESSION_HOURS` and either flags them (`Missed Punch Out`) or
    auto-closes them when `ATTENDANCE_AUTO_CLOSE_FORGOTTEN_SESSIONS=True`.
    """
    from .models import StaffAttendance, ActivityLog

    now = reference_time or timezone.now()
    limit_hours = (
        int(max_open_hours)
        if max_open_hours is not None
        else int(getattr(settings, "ATTENDANCE_MAX_OPEN_SESSION_HOURS", 16))
    )
    should_auto_close = (
        bool(auto_close)
        if auto_close is not None
        else bool(getattr(settings, "ATTENDANCE_AUTO_CLOSE_FORGOTTEN_SESSIONS", False))
    )
    cutoff = now - timedelta(hours=limit_hours)

    stale_sessions = list(
        StaffAttendance.objects.filter(
            punch_out_time__isnull=True,
            punch_in_time__lte=cutoff,
        ).select_related("user")
    )

    flagged_ids = []
    auto_closed_ids = []
    for session in stale_sessions:
        session.is_flagged_missing_punch_out = True
        session.status = StaffAttendance.AttendanceStatus.MISSED_PUNCH_OUT
        if should_auto_close:
            session.punch_out_time = session.punch_in_time + timedelta(hours=limit_hours)
            session.auto_closed = True
            auto_closed_ids.append(session.id)
        else:
            flagged_ids.append(session.id)
        session.save()

        ActivityLog.objects.create(
            actor=None,
            actor_username="system",
            actor_role="SYSTEM",
            action="ATTENDANCE_AUTO_CLOSED" if should_auto_close else "ATTENDANCE_MISSING_PUNCH_OUT_FLAGGED",
            entity_type="StaffAttendance",
            entity_id=str(session.id),
            metadata={
                "user": session.user.username,
                "date": str(session.date),
                "punch_in_time": session.punch_in_time.isoformat(),
                "auto_closed": should_auto_close,
                "max_open_hours": limit_hours,
            },
        )
        dispatch_domain_event(
            "ATTENDANCE_MISSING_PUNCH_OUT",
            entity_id=f"attendance:{session.id}",
            dedup_key="auto_closed" if should_auto_close else "flagged",
            recipients=[session.user],
            title="Attendance Alert: Forgotten Punch-Out Detected",
            message=(
                f"Your attendance session from {session.date} had no punch-out after {limit_hours} hours "
                f"and has been {'automatically closed' if should_auto_close else 'flagged for HR review'}."
            ),
            link="/attendance",
            notification_type="ATTENDANCE_ALERT",
        )

    return {
        "checked": len(stale_sessions),
        "flagged_count": len(flagged_ids),
        "auto_closed_count": len(auto_closed_ids),
        "flagged_ids": flagged_ids,
        "auto_closed_ids": auto_closed_ids,
        "max_open_hours": limit_hours,
        "auto_close_enabled": should_auto_close,
    }
