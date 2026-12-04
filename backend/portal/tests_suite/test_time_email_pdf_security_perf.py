"""
6. Time-based tests with freezegun (9:00 AM reminders using extended due date, overdue sweep,
   attendance auto-close & overnight sessions).
7. Email tests with locmem (recipients, content, 1 event = 1 email + 1 portal notification).
8. PDF tests with pdfplumber (required fields, unique ID, Beat logo present).
9. File security tests (private files blocked for anon/other intern, upload type/size checks).
10. Query-count tests (django_assert_num_queries on dashboards and lists).
"""
from datetime import date, datetime, timedelta
import io
import pdfplumber
import pytest
from freezegun import freeze_time
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from portal.models import (
    ProjectAssignmentStatus, Notification, EmailLog, Certificate, StaffAttendance, UserRole,
)
from portal.events import DomainEventType, dispatch_domain_event
from portal.tasks import (
    send_daily_deadline_reminders,
    flag_or_autoclose_forgotten_attendance_sessions,
)
from .factories import (
    InternFactory, ProjectFactory, ProjectAssignmentFactory,
)


@pytest.mark.django_db
@pytest.mark.req("INT-20", "INT-T27", "INT-T28", "INT-T29", "MEN-T30")
def test_freezegun_deadline_reminder_uses_extended_date_and_skips_completed(mentor_user, intern_user):
    proj = ProjectFactory(created_by=mentor_user)

    # Assignment 1: due tomorrow (2026-05-11) -> SHOULD receive reminder at 09:00 on 2026-05-10
    a_due = ProjectAssignmentFactory(
        project=proj, intern=intern_user, mentor=mentor_user,
        assigned_date=date(2026, 5, 1), due_date=date(2026, 5, 11),
        status=ProjectAssignmentStatus.IN_PROGRESS,
    )
    # Assignment 2: already completed -> must NOT receive reminder
    ProjectAssignmentFactory(
        project=proj, intern=intern_user, mentor=mentor_user,
        assigned_date=date(2026, 5, 1), due_date=date(2026, 5, 11),
        status=ProjectAssignmentStatus.COMPLETED,
    )
    # Assignment 3: past due -> marked OVERDUE by scheduled job
    a_past = ProjectAssignmentFactory(
        project=proj, intern=intern_user, mentor=mentor_user,
        assigned_date=date(2026, 5, 1), due_date=date(2026, 5, 8),
        status=ProjectAssignmentStatus.ASSIGNED,
    )

    with freeze_time("2026-05-10 09:00:00+05:30"):
        mail.outbox.clear()
        res1 = send_daily_deadline_reminders()
        assert res1["sent"] == 1
        assert res1["overdue_marked"] >= 1
        a_past.refresh_from_db()
        assert a_past.status == ProjectAssignmentStatus.OVERDUE
        assert any(intern_user.email in m.to for m in mail.outbox)

        # Re-running at the same day produces ZERO duplicate reminders
        res2 = send_daily_deadline_reminders()
        assert res2["sent"] == 0
        assert res2["skipped_duplicates"] >= 1

        # Extend due date to 2026-05-15 -> reminder fires on 2026-05-14
        a_due.due_date = date(2026, 5, 15)
        a_due.save(update_fields=["due_date"])

    with freeze_time("2026-05-14 09:00:00+05:30"):
        mail.outbox.clear()
        res3 = send_daily_deadline_reminders()
        assert res3["sent"] == 1
        assert len(mail.outbox) >= 1


@pytest.mark.django_db
@pytest.mark.req("C-14", "C-15", "C-16", "C-17", "C-18", "C-20", "HR-30", "MEN-34", "INT-21")
def test_freezegun_attendance_overnight_double_punch_and_autoclose(mentor_client, mentor_user, hr_client):
    # Punch out without punch in -> blocked (C-17)
    assert mentor_client.post("/api/attendance/punch-out/", {}, format="json").status_code == 400

    # Overnight shift: punch in 22:00, punch out 02:30 next day -> 4.5h
    with freeze_time("2026-05-10 22:00:00+05:30"):
        p_in = mentor_client.post("/api/attendance/punch-in/", {}, format="json")
        assert p_in.status_code == 201
        # Double punch-in blocked (C-16)
        assert mentor_client.post("/api/attendance/punch-in/", {}, format="json").status_code == 400

    with freeze_time("2026-05-11 02:30:00+05:30"):
        p_out = mentor_client.post("/api/attendance/punch-out/", {}, format="json")
        assert p_out.status_code == 200
        assert float(p_out.data["total_hours"]) == pytest.approx(4.5, abs=0.05)

    # Forgotten session left open > 16h -> auto-closed by sweep (C-18)
    with freeze_time("2026-05-12 08:00:00+05:30"):
        StaffAttendance.objects.create(
            user=mentor_user,
            role=UserRole.MENTOR,
            date=date(2026, 5, 11),
            punch_in_time=timezone.make_aware(datetime(2026, 5, 11, 9, 0)),
        )
        sweep = flag_or_autoclose_forgotten_attendance_sessions(auto_close=True)
        assert sweep["auto_closed_count"] >= 1
        rec = StaffAttendance.objects.filter(user=mentor_user, date=date(2026, 5, 11)).first()
        assert rec.is_flagged_missing_punch_out is True
        assert rec.auto_closed is True
        assert rec.punch_out_time is not None

    # HR CSV export succeeds (HR-T41)
    csv_res = hr_client.get("/api/attendance/export/?format=csv")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res["Content-Type"]


@pytest.mark.django_db
@pytest.mark.req("C-13", "INT-18", "INT-19", "INV-08")
def test_domain_event_single_email_and_portal_notification_dedup(intern_user):
    mail.outbox.clear()
    dispatch_domain_event(
        DomainEventType.PROJECT_ASSIGNED,
        entity_id="pytest-dedup-001",
        recipients=[intern_user],
        title="New Project Assigned",
        message="Please start your Data Analytics project.",
        link="/intern/projects",
    )
    # Re-dispatch identical event -> must NOT duplicate
    dispatch_domain_event(
        DomainEventType.PROJECT_ASSIGNED,
        entity_id="pytest-dedup-001",
        recipients=[intern_user],
        title="New Project Assigned",
        message="Please start your Data Analytics project.",
        link="/intern/projects",
    )
    assert Notification.objects.filter(recipient=intern_user, event_id__contains="pytest-dedup-001").count() == 1
    assert EmailLog.objects.filter(recipient_email=intern_user.email, event_id__contains="pytest-dedup-001").count() == 1
    assert len(mail.outbox) == 1


@pytest.mark.django_db
@pytest.mark.req("ADM-05", "ADM-10", "HR-26", "HR-T35", "INT-16", "INT-T24")
def test_certificate_pdf_contents_with_pdfplumber(admin_client, mentor_client, hr_client, intern_client, mentor_user, intern_user):
    # Configure certificate template
    admin_client.put(
        "/api/admin/template/",
        {
            "organisation": "Beat Analytics Academy",
            "programTitle": "Data Analytics Fellowship",
            "bodyText": "has successfully completed the fellowship program.",
            "signatoryName": "Dr. Maya Rao",
            "signatoryTitle": "Director of Engineering",
            "accentColor": "#4C3D9F",
        },
        format="json",
    )
    # Mentor completes internship -> HR approves -> PDF generated
    assert mentor_client.post(f"/api/mentor/interns/{intern_user.id}/complete-internship/", {}, format="json").status_code in (200, 201)
    cert = Certificate.objects.get(intern=intern_user)
    assert hr_client.post(f"/api/hr/certificates/{cert.id}/approve/").status_code == 200
    cert.refresh_from_db()

    # Intern downloads PDF -> inspect text with pdfplumber
    dl = intern_client.get(f"/api/hr/certificates/{cert.id}/download/")
    assert dl.status_code == 200
    assert dl["Content-Type"] == "application/pdf"

    with pdfplumber.open(io.BytesIO(dl.content)) as pdf:
        full_text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        # Verify required fields + unique certificate number + signatory
        assert intern_user.get_full_name() in full_text
        assert "Data Analytics Fellowship" in full_text
        assert cert.certificate_number in full_text
        assert "Dr. Maya Rao" in full_text
        # Logo embedded as image object on the PDF page
        assert len(pdf.pages[0].images) >= 1


@pytest.mark.django_db
@pytest.mark.req("MEN-07", "MEN-T08", "MEN-T09", "INT-T08", "INT-T13", "INV-10", "SEC-02", "SEC-03")
def test_private_file_security_and_upload_validation(
    anon_client, mentor_client, intern_client, intern2_client, mentor_user, intern_user,
):
    # Non-PDF instruction document rejected (MEN-T08)
    fake_exe = SimpleUploadedFile("malware.exe", b"MZ-fake-binary", content_type="application/octet-stream")
    bad_proj = mentor_client.post(
        "/api/mentor/projects/",
        {
            "title": "Bad Upload",
            "instructions": "Test",
            "instruction_pdf": fake_exe,
        },
        format="multipart",
    )
    assert bad_proj.status_code == 400

    # Valid PDF instruction uploaded
    valid_pdf = SimpleUploadedFile("guide.pdf", b"%PDF-1.4\n1 0 obj<<>>endobj\n%%EOF", content_type="application/pdf")
    good_proj = mentor_client.post(
        "/api/mentor/projects/",
        {
            "title": "Secure PDF Project",
            "instructions": "Read the PDF",
            "instruction_pdf": valid_pdf,
        },
        format="multipart",
    )
    assert good_proj.status_code == 201
    proj_id = good_proj.data["id"]

    ProjectAssignmentFactory(project_id=proj_id, intern=intern_user, mentor=mentor_user)
    file_url = f"/api/projects/{proj_id}/instruction-pdf/"

    # Anonymous & unassigned Intern 2 blocked; assigned Intern 1 allowed with nosniff
    assert anon_client.get(file_url).status_code == 401
    assert intern2_client.get(file_url).status_code == 403
    ok_dl = intern_client.get(file_url)
    assert ok_dl.status_code == 200
    assert ok_dl["X-Content-Type-Options"] == "nosniff"


@pytest.mark.django_db
@pytest.mark.req("NF-05", "SEC-05")
def test_query_count_bounds_on_dashboards_and_lists(
    django_assert_max_num_queries, admin_client, mentor_client, mentor_user,
):
    proj = ProjectFactory(created_by=mentor_user)
    for _ in range(6):
        intr = InternFactory(assigned_mentor=mentor_user)
        ProjectAssignmentFactory(project=proj, intern=intr, mentor=mentor_user)

    # Mentor assignments list must not suffer from N+1 queries
    with django_assert_max_num_queries(12):
        res = mentor_client.get("/api/mentor/assignments/")
        assert res.status_code == 200
        assert len(res.data) == 6

    # Mentor dashboard stays bounded
    with django_assert_max_num_queries(25):
        res_dash = mentor_client.get("/api/mentor/dashboard/")
        assert res_dash.status_code == 200

    # Admin dashboard stays bounded
    with django_assert_max_num_queries(35):
        res_admin = admin_client.get("/api/admin/dashboard/")
        assert res_admin.status_code == 200
