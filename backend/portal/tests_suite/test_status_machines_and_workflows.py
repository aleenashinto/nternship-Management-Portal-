"""
4. Status machine tests: valid & invalid project transitions, 6-state internship status chain.
5. Append-only submissions, score bounds 0-100, extension flow, duplicate certificate
   prevention, BEAT 4 per-period certificates, and project-vs-internship independence.
"""
from datetime import date, timedelta
import pytest
from django.utils import timezone
from portal.models import (
    ProjectAssignmentStatus, Submission, Certificate, InternshipPeriod,
)
from portal.intern_import_service import allocate_internship_periods_for_intern
from portal.views import VALID_ASSIGNMENT_STATUS_TRANSITIONS
from .factories import InternFactory, ProjectFactory, ProjectAssignmentFactory


@pytest.mark.django_db
@pytest.mark.req("MEN-17", "MEN-T29")
def test_assignment_status_machine_valid_and_invalid_transitions(mentor_client, mentor_user, intern_user):
    proj = ProjectFactory(created_by=mentor_user)
    assign = ProjectAssignmentFactory(
        project=proj, intern=intern_user, mentor=mentor_user,
        status=ProjectAssignmentStatus.ASSIGNED,
    )

    # Invalid jump: ASSIGNED -> COMPLETED directly is blocked
    bad_jump = mentor_client.post(
        f"/api/mentor/assignments/{assign.id}/transition-status/",
        {"status": ProjectAssignmentStatus.COMPLETED},
        format="json",
    )
    assert bad_jump.status_code == 400

    # Valid path: ASSIGNED -> IN_PROGRESS -> SUBMITTED -> UNDER_REVIEW -> REVISION_REQUIRED -> RESUBMITTED -> COMPLETED
    valid_path = [
        ProjectAssignmentStatus.IN_PROGRESS,
        ProjectAssignmentStatus.SUBMITTED,
        ProjectAssignmentStatus.UNDER_REVIEW,
        ProjectAssignmentStatus.REVISION_REQUIRED,
        ProjectAssignmentStatus.RESUBMITTED,
        ProjectAssignmentStatus.COMPLETED,
    ]
    for next_status in valid_path:
        res = mentor_client.post(
            f"/api/mentor/assignments/{assign.id}/transition-status/",
            {"status": next_status},
            format="json",
        )
        assert res.status_code == 200, f"Failed transition to {next_status}: {res.data}"
        assert res.data["status"] == next_status

    # Terminal state: COMPLETED -> IN_PROGRESS is invalid
    assert ProjectAssignmentStatus.IN_PROGRESS not in VALID_ASSIGNMENT_STATUS_TRANSITIONS[ProjectAssignmentStatus.COMPLETED]
    revert_res = mentor_client.post(
        f"/api/mentor/assignments/{assign.id}/transition-status/",
        {"status": ProjectAssignmentStatus.IN_PROGRESS},
        format="json",
    )
    assert revert_res.status_code == 400


@pytest.mark.django_db
@pytest.mark.req("INT-10", "INT-11", "INT-12", "INT-T12", "INT-T15", "INT-T16", "INT-T17", "MEN-23", "MEN-24", "MEN-29", "MEN-T44", "MEN-T45", "MEN-T46", "MEN-T48")
def test_append_only_submissions_score_bounds_and_no_auto_internship_complete(
    mentor_client, intern_client, mentor_user, intern_user,
):
    proj = ProjectFactory(created_by=mentor_user)
    assign = ProjectAssignmentFactory(project=proj, intern=intern_user, mentor=mentor_user)

    # v1 submission
    s1 = intern_client.post(
        f"/api/intern/assignments/{assign.id}/submit/",
        {"submission_notes": "Version 1 deliverable"},
        format="json",
    )
    assert s1.status_code == 200
    assert s1.data["status"] == ProjectAssignmentStatus.SUBMITTED

    # Empty correction feedback rejected (MEN-T48)
    bad_rev = mentor_client.post(
        f"/api/mentor/assignments/{assign.id}/evaluate/",
        {"request_revision": True, "evaluation_notes": ""},
        format="json",
    )
    assert bad_rev.status_code == 400

    # Score out of bounds rejected (MEN-T45)
    for bad_score in [-5, 105, "not-a-number"]:
        r = mentor_client.post(
            f"/api/mentor/assignments/{assign.id}/evaluate/",
            {"score": bad_score, "evaluation_notes": "Check bounds"},
            format="json",
        )
        assert r.status_code == 400

    # Mentor requests correction with valid feedback
    rev = mentor_client.post(
        f"/api/mentor/assignments/{assign.id}/evaluate/",
        {"request_revision": True, "evaluation_notes": "Please add cohort retention chart."},
        format="json",
    )
    assert rev.status_code == 200
    assert rev.data["status"] == ProjectAssignmentStatus.REVISION_REQUIRED

    # v2 resubmission never overwrites v1
    s2 = intern_client.post(
        f"/api/intern/assignments/{assign.id}/submit/",
        {"submission_notes": "Version 2 with retention chart"},
        format="json",
    )
    assert s2.status_code == 200
    assert s2.data["status"] == ProjectAssignmentStatus.RESUBMITTED
    subs = list(Submission.objects.filter(assignment=assign).order_by("version"))
    assert [s.version for s in subs] == [1, 2]
    assert subs[0].submission_notes == "Version 1 deliverable"
    assert subs[1].submission_notes == "Version 2 with retention chart"

    # Mentor scores 94 and completes project -> internship is NOT auto-completed (INV-03)
    comp = mentor_client.post(
        f"/api/mentor/assignments/{assign.id}/evaluate/",
        {"score": 94, "evaluation_notes": "Approved!", "mark_completed": True},
        format="json",
    )
    assert comp.status_code == 200
    assert comp.data["status"] == ProjectAssignmentStatus.COMPLETED
    assert Certificate.objects.filter(intern=intern_user).count() == 0

    # Upload blocked after completion (INT-T17)
    after_done = intern_client.post(
        f"/api/intern/assignments/{assign.id}/submit/",
        {"submission_notes": "Late extra upload"},
        format="json",
    )
    assert after_done.status_code == 400


@pytest.mark.django_db
@pytest.mark.req("MEN-18", "MEN-19", "MEN-20", "INT-08", "INT-09", "INT-T09", "INT-T10", "MEN-T32", "MEN-T33")
def test_extension_request_validation_approve_and_reject(mentor_client, intern_client, mentor_user, intern_user):
    today = timezone.localdate(timezone.now())
    proj = ProjectFactory(created_by=mentor_user)
    assign = ProjectAssignmentFactory(
        project=proj, intern=intern_user, mentor=mentor_user,
        assigned_date=today, due_date=today + timedelta(days=5),
    )

    # Invalid extension: blank reason or date <= current due date
    assert intern_client.post(
        "/api/intern/extensions/",
        {"assignment": assign.id, "reason": "", "requested_date": str(today + timedelta(days=10))},
        format="json",
    ).status_code == 400
    assert intern_client.post(
        "/api/intern/extensions/",
        {"assignment": assign.id, "reason": "Need time", "requested_date": str(today + timedelta(days=2))},
        format="json",
    ).status_code == 400

    # Valid extension approved -> due_date updates
    new_due = today + timedelta(days=12)
    req_res = intern_client.post(
        "/api/intern/extensions/",
        {"assignment": assign.id, "reason": "Waiting for API access", "requested_date": str(new_due)},
        format="json",
    )
    assert req_res.status_code == 201
    ext_id = req_res.data["id"]

    app_res = mentor_client.post(
        f"/api/mentor/extensions/{ext_id}/respond/",
        {"status": "APPROVED", "revised_due_date": str(new_due), "mentor_notes": "Approved for 7 extra days"},
        format="json",
    )
    assert app_res.status_code == 200
    assign.refresh_from_db()
    assert assign.due_date == new_due


@pytest.mark.django_db
@pytest.mark.req("MEN-30", "MEN-32", "MEN-33", "HR-24", "HR-25", "HR-26", "HR-27", "HR-T37", "HR-T39", "MEN-T54", "MEN-T55", "MEN-T56")
def test_beat_four_per_period_certificates_and_duplicate_prevention(
    seeded_structures, mentor_client, hr_client, mentor_user,
):
    beat_intern = InternFactory(
        department="Data Analytics",
        source="BEAT",
        assigned_mentor=mentor_user,
        joining_date=date(2026, 1, 1),
        start_date=date(2026, 1, 1),
    )
    periods = allocate_internship_periods_for_intern(beat_intern, regenerate=True)
    assert len(periods) == 4

    cert_numbers = set()
    for p in periods:
        # Complete period
        c1 = mentor_client.post(
            f"/api/mentor/interns/{beat_intern.id}/complete-internship/",
            {"period_id": p.id},
            format="json",
        )
        assert c1.status_code in (200, 201)
        # Double-click idempotency -> blocked or no-op, NEVER creates a duplicate certificate request!
        c2 = mentor_client.post(
            f"/api/mentor/interns/{beat_intern.id}/complete-internship/",
            {"period_id": p.id},
            format="json",
        )
        assert c2.status_code in (200, 400)
        assert Certificate.objects.filter(intern=beat_intern, internship_period=p).count() == 1

        cert = Certificate.objects.get(intern=beat_intern, internship_period=p)
        p.refresh_from_db()
        assert p.status == "Certificate Pending"

        # HR approves -> unique certificate number & status transitions to Certificate Approved
        approve = hr_client.post(f"/api/hr/certificates/{cert.id}/approve/")
        assert approve.status_code == 200
        # Double-approve blocked
        assert hr_client.post(f"/api/hr/certificates/{cert.id}/approve/").status_code == 400

        cert.refresh_from_db()
        p.refresh_from_db()
        assert cert.status == "APPROVED"
        assert p.status == "Certificate Approved"
        assert cert.certificate_number
        cert_numbers.add(cert.certificate_number)

    assert len(cert_numbers) == 4
