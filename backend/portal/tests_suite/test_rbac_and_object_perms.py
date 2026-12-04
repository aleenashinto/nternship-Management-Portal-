"""
1. Parametrised RBAC matrix (every endpoint x every role)
2. Object-level permissions (intern vs intern, mentor vs mentor, cross-mentor grant/revoke)
3. Common Auth controls (valid/invalid login, lockout, weak password, deactivated user)
"""
import pytest
from portal.models import UserRole
from .factories import (
    AdminFactory, HRFactory, MentorFactory, InternFactory,
    ProjectFactory, ProjectAssignmentFactory,
)


# 1. Parametrised RBAC Matrix: (endpoint, expected_anon, expected_intern, expected_mentor, expected_hr, expected_admin)
RBAC_MATRIX = [
    ("/api/public/website-config/", 200, 200, 200, 200, 200),
    ("/api/admin/dashboard/", 401, 403, 403, 403, 200),
    ("/api/admin/staff/", 401, 403, 403, 403, 200),
    ("/api/admin/grants/", 401, 403, 403, 403, 200),
    ("/api/admin/logs/", 401, 403, 403, 403, 200),
    ("/api/admin/template/", 401, 403, 403, 403, 200),
    ("/api/admin/branding/", 401, 403, 403, 403, 200),
    ("/api/admin/theme/", 401, 403, 403, 403, 200),
    ("/api/admin/departments/", 401, 200, 200, 200, 200),
    ("/api/admin/sources/", 401, 200, 200, 200, 200),
    ("/api/hr/dashboard/", 401, 403, 403, 200, 200),
    ("/api/hr/mentors/", 401, 403, 403, 200, 200),
    ("/api/hr/interns/", 401, 403, 403, 200, 200),
    ("/api/hr/certificates/", 401, 403, 403, 200, 200),
    ("/api/hr/interns/import/history/", 401, 403, 403, 200, 200),
    ("/api/mentor/dashboard/", 401, 403, 200, 403, 200),
    ("/api/mentor/projects/", 401, 403, 200, 200, 200),
    ("/api/mentor/interns/", 401, 403, 200, 403, 200),
    ("/api/mentor/assignments/", 401, 403, 200, 403, 200),
    ("/api/mentor/extensions/", 401, 403, 200, 403, 200),
    ("/api/mentor/presentations/", 401, 403, 200, 403, 200),
    ("/api/intern/profile/", 401, 200, 403, 403, 200),
    ("/api/intern/assignments/", 401, 200, 403, 403, 200),
    ("/api/intern/extensions/", 401, 200, 403, 403, 200),
    ("/api/intern/presentations/", 401, 200, 403, 403, 200),
    ("/api/intern/certificate/", 401, 200, 403, 403, 200),
    ("/api/internship-structures/", 401, 200, 200, 200, 200),
    ("/api/notifications/", 401, 200, 200, 200, 200),
    ("/api/attendance/today/", 401, 200, 200, 200, 200),
    ("/api/admin/email-logs/", 401, 403, 403, 200, 200),
]


@pytest.mark.django_db
@pytest.mark.req("ADM-01", "C-07", "C-08", "INV-09", "SEC-01")
@pytest.mark.parametrize(
    "endpoint,exp_anon,exp_intern,exp_mentor,exp_hr,exp_admin",
    RBAC_MATRIX,
    ids=[row[0] for row in RBAC_MATRIX],
)
def test_rbac_matrix_all_endpoints_x_all_roles(
    endpoint, exp_anon, exp_intern, exp_mentor, exp_hr, exp_admin,
    anon_client, intern_client, mentor_client, hr_client, admin_client,
):
    assert anon_client.get(endpoint).status_code == exp_anon
    assert intern_client.get(endpoint).status_code == exp_intern
    assert mentor_client.get(endpoint).status_code == exp_mentor
    assert hr_client.get(endpoint).status_code == exp_hr
    assert admin_client.get(endpoint).status_code == exp_admin


@pytest.mark.django_db
@pytest.mark.req("ADM-02", "ADM-03", "ADM-T03", "ADM-T04", "ADM-T05", "ADM-T06")
def test_admin_staff_crud_and_cannot_create_intern(admin_client):
    # Admin creates HR & Mentor
    hr_res = admin_client.post(
        "/api/admin/staff/",
        {"name": "New HR", "email": "newhr@beat.test", "role": "HR", "phone": "+919876543210"},
        format="json",
    )
    assert hr_res.status_code == 201
    assert hr_res.data["must_change_password"] is True

    # Duplicate email rejected
    dup_res = admin_client.post(
        "/api/admin/staff/",
        {"name": "Dup HR", "email": "newhr@beat.test", "role": "HR"},
        format="json",
    )
    assert dup_res.status_code == 400

    # Admin CANNOT create INTERN via /api/admin/staff/
    intern_attempt = admin_client.post(
        "/api/admin/staff/",
        {"name": "Bad Intern", "email": "badintern@beat.test", "role": "INTERN"},
        format="json",
    )
    assert intern_attempt.status_code == 400


@pytest.mark.django_db
@pytest.mark.req("C-01", "C-02", "C-03", "C-04", "C-05", "C-09", "HR-01", "INT-01")
def test_auth_login_rate_limit_deactivated_and_weak_password(anon_client, intern_client, intern_user):
    # Valid login with email
    ok = anon_client.post(
        "/api/auth/login/",
        {"username": intern_user.email, "password": "BeatPass123"},
        format="json",
    )
    assert ok.status_code == 200
    assert "access" in ok.data

    # Rate limit after 5 failed attempts -> 429
    for _ in range(5):
        bad = anon_client.post(
            "/api/auth/login/",
            {"username": intern_user.email, "password": "WrongPassword!"},
            format="json",
        )
        assert bad.status_code == 401
    locked = anon_client.post(
        "/api/auth/login/",
        {"username": intern_user.email, "password": "WrongPassword!"},
        format="json",
    )
    assert locked.status_code == 429

    # Deactivated user blocked
    inactive = MentorFactory(is_active=False)
    res_inactive = anon_client.post(
        "/api/auth/login/",
        {"username": inactive.email, "password": "BeatPass123"},
        format="json",
    )
    assert res_inactive.status_code == 403

    # Weak passwords rejected
    for weak in ["1234", "12345678", "abcdefgh"]:
        r = intern_client.post("/api/auth/change-password/", {"new_password": weak}, format="json")
        assert r.status_code == 400


@pytest.mark.django_db
@pytest.mark.req("INT-02", "INT-T02", "MEN-09", "MEN-10", "MEN-T13", "MEN-T16", "ADM-04", "ADM-T09")
def test_object_level_permissions_intern_and_mentor_and_grants(
    admin_client, mentor_client, mentor2_client, intern_client, intern2_client,
    mentor_user, mentor2_user, intern_user, intern2_user,
):
    proj_m1 = ProjectFactory(created_by=mentor_user)
    proj_m2 = ProjectFactory(created_by=mentor2_user)
    assign_i1 = ProjectAssignmentFactory(project=proj_m1, intern=intern_user, mentor=mentor_user)
    assign_i2 = ProjectAssignmentFactory(project=proj_m2, intern=intern2_user, mentor=mentor2_user)

    # Intern 1 cannot access Intern 2's assignment
    assert intern_client.get(f"/api/intern/assignments/{assign_i1.id}/").status_code == 200
    assert intern_client.get(f"/api/intern/assignments/{assign_i2.id}/").status_code == 404

    # Mentor 1 cannot edit Mentor 2's project or view Mentor 2's intern
    assert mentor_client.patch(f"/api/mentor/projects/{proj_m2.id}/", {"title": "Hijacked"}, format="json").status_code in (403, 404)
    assert mentor_client.get(f"/api/mentor/interns/{intern2_user.id}/").status_code in (403, 404)

    # Admin grants Mentor 1 access to Mentor 2's interns -> now allowed!
    grant_res = admin_client.post(
        "/api/admin/grants/",
        {"owner_mentor": mentor2_user.id, "grantee_mentor": mentor_user.id},
        format="json",
    )
    assert grant_res.status_code == 201
    grant_id = grant_res.data["id"]
    assert mentor_client.get(f"/api/mentor/interns/{intern2_user.id}/").status_code == 200

    # Admin revokes grant -> blocked again!
    revoke_res = admin_client.delete("/api/admin/grants/", {"id": grant_id}, format="json")
    assert revoke_res.status_code == 200
    assert mentor_client.get(f"/api/mentor/interns/{intern2_user.id}/").status_code in (403, 404)
