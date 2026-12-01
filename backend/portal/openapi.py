from django.http import JsonResponse, HttpResponse
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny

OPENAPI_SPEC = {
    "openapi": "3.0.3",
    "info": {
        "title": "Beat Internship Management Portal API",
        "version": "2.0.0",
        "description": (
            "Production Role-Based Internship Lifecycle API covering Admin, HR Manager, Mentor, and Intern "
            "workflows, BEAT 4x1-Month allocation, append-only submissions, template-driven certificates, "
            "central domain-event notifications, attendance tracking, and private RBAC file storage."
        ),
    },
    "components": {
        "securitySchemes": {
            "bearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
        }
    },
    "security": [{"bearerAuth": []}],
    "paths": {
        # Auth
        "/api/auth/login/": {"post": {"summary": "Email/username login with 5-attempt rate limit & JWT tokens", "tags": ["Auth"]}},
        "/api/auth/refresh/": {"post": {"summary": "Refresh JWT access token", "tags": ["Auth"]}},
        "/api/auth/me/": {
            "get": {"summary": "Current authenticated user profile", "tags": ["Auth"]},
            "patch": {"summary": "Update own profile (role escalation blocked)", "tags": ["Auth"]},
        },
        "/api/auth/change-password/": {"post": {"summary": "Mandatory first-login or voluntary password change", "tags": ["Auth"]}},

        # Admin Governance & Branding
        "/api/admin/dashboard/": {"get": {"summary": "Admin KPIs, mentor distribution, dept/source breakdown, attendance today", "tags": ["Admin"]}},
        "/api/admin/staff/": {
            "get": {"summary": "List HR Manager and Mentor staff accounts", "tags": ["Admin"]},
            "post": {"summary": "Create HR Manager or Mentor (Intern creation blocked per ADM-03)", "tags": ["Admin"]},
            "patch": {"summary": "Edit, activate, or deactivate HR/Mentor account", "tags": ["Admin"]},
        },
        "/api/admin/grants/": {
            "get": {"summary": "List active cross-mentor intern visibility grants (ADM-04)", "tags": ["Admin"]},
            "post": {"summary": "Grant a mentor visibility over another mentor's interns", "tags": ["Admin"]},
            "delete": {"summary": "Revoke cross-mentor grant", "tags": ["Admin"]},
        },
        "/api/admin/departments/": {
            "get": {"summary": "List Departments (ADM-08)", "tags": ["Admin"]},
            "post": {"summary": "Create Department (Admin only)", "tags": ["Admin"]},
        },
        "/api/admin/sources/": {
            "get": {"summary": "List Source options (ADM-08)", "tags": ["Admin"]},
            "post": {"summary": "Create Source option (Admin only)", "tags": ["Admin"]},
        },
        "/api/admin/template/": {
            "get": {"summary": "Get Certificate PDF template configuration", "tags": ["Admin"]},
            "put": {"summary": "Update Certificate PDF template (organisation, program, signatory, accent)", "tags": ["Admin"]},
        },
        "/api/admin/logs/": {"get": {"summary": "Filterable system-wide ActivityLog viewer (ADM-11)", "tags": ["Admin"]}},
        "/api/admin/email-logs/": {"get": {"summary": "List de-duplicated EmailLog delivery records (HR & Admin)", "tags": ["Notifications"]}},
        "/api/admin/email-logs/{id}/retry/": {"post": {"summary": "Retry failed EmailLog delivery", "tags": ["Notifications"]}},
        "/api/admin/branding/": {
            "get": {"summary": "Get branding settings", "tags": ["Branding"]},
            "put": {"summary": "Update branding site name & logo settings", "tags": ["Branding"]},
        },
        "/api/admin/branding/upload/": {"post": {"summary": "Upload validated brand logo variant (syncs SiteSetting)", "tags": ["Branding"]}},
        "/api/admin/branding/logo/": {"delete": {"summary": "Reset brand logo variant to default", "tags": ["Branding"]}},
        "/api/public/website-config/": {"get": {"summary": "Public published branding, logo, and theme config", "tags": ["Branding"]}},

        # HR Module
        "/api/hr/dashboard/": {"get": {"summary": "HR KPIs, pending certificates, mentor distribution, dept/source & attendance today", "tags": ["HR"]}},
        "/api/hr/mentors/": {
            "get": {"summary": "List mentors with shift hours & assigned intern counts", "tags": ["HR"]},
            "post": {"summary": "Create mentor account", "tags": ["HR"]},
        },
        "/api/hr/interns/": {
            "get": {"summary": "List interns with Department/Source filters, search, sort & optional pagination", "tags": ["HR"]},
            "post": {"summary": "Register intern (HR only; auto-allocates BEAT 4x1M periods & sends welcome email)", "tags": ["HR"]},
        },
        "/api/hr/interns/{id}/assign-mentor/": {"post": {"summary": "Assign or reassign mentor (no upper cap, updates counts & logs)", "tags": ["HR"]}},
        "/api/hr/interns/import/preview/": {"post": {"summary": "Preview CSV/Excel bulk intern import", "tags": ["HR"]}},
        "/api/hr/interns/import/confirm/": {"post": {"summary": "Confirm bulk intern import", "tags": ["HR"]}},
        "/api/hr/interns/export/": {"get": {"summary": "Export interns to CSV or Excel (.xlsx)", "tags": ["HR"]}},

        # Internship Structure & Periods
        "/api/internship-structures/": {
            "get": {"summary": "List Internship Structures with actual vs planned project counts", "tags": ["Structure"]},
            "post": {"summary": "Create Internship Structure (Admin only)", "tags": ["Structure"]},
        },
        "/api/internship-structures/{id}/": {
            "patch": {"summary": "Edit Internship Structure (Admin & HR)", "tags": ["Structure"]},
            "delete": {"summary": "Delete Internship Structure (Admin only)", "tags": ["Structure"]},
        },
        "/api/internship-periods/": {"get": {"summary": "List allocated InternshipPeriod records (role-scoped)", "tags": ["Periods"]}},
        "/api/internship-periods/{id}/complete/": {"post": {"summary": "Mentor completes a 1-month BEAT period & creates CertificateRequest", "tags": ["Certificates"]}},

        # Certificates
        "/api/hr/certificates/": {"get": {"summary": "List certificate approval requests (HR & Admin)", "tags": ["Certificates"]}},
        "/api/hr/certificates/{id}/approve/": {"post": {"summary": "Approve certificate, generate private PDF & notify intern", "tags": ["Certificates"]}},
        "/api/hr/certificates/{id}/reject/": {"post": {"summary": "Reject certificate request with reason & notify intern", "tags": ["Certificates"]}},
        "/api/certificates/{id}/download/": {"get": {"summary": "Authorised private PDF download for approved certificate", "tags": ["Private Files"]}},

        # Mentor Module
        "/api/mentor/dashboard/": {"get": {"summary": "Mentor KPIs & breakdowns strictly scoped to own interns", "tags": ["Mentor"]}},
        "/api/mentor/interns/": {"get": {"summary": "List mentor's assigned interns (plus cross-mentor grants)", "tags": ["Mentor"]}},
        "/api/mentor/interns/{id}/": {"get": {"summary": "View full intern profile with MEN-11 fields & 4 BEAT periods", "tags": ["Mentor"]}},
        "/api/mentor/interns/{id}/notes/": {
            "get": {"summary": "List individual dated MentorNote records", "tags": ["Mentor"]},
            "post": {"summary": "Add permanent dated MentorNote record", "tags": ["Mentor"]},
        },
        "/api/mentor/interns/{id}/complete-internship/": {"post": {"summary": "Mentor marks internship (or period_id) completed & creates CertificateRequest", "tags": ["Certificates"]}},
        "/api/mentor/projects/": {
            "get": {"summary": "List reusable projects (with duration_value & duration_unit)", "tags": ["Projects"]},
            "post": {"summary": "Create reusable project (PDF-only instructions validated)", "tags": ["Projects"]},
        },
        "/api/mentor/assignments/": {
            "get": {"summary": "List assignments (prefetched submissions & evaluations, optional pagination)", "tags": ["Assignments"]},
            "post": {"summary": "Assign project with auto-calculated due date & MEN-16 period validation", "tags": ["Assignments"]},
        },
        "/api/mentor/assignments/{id}/transition-status/": {"post": {"summary": "Apply valid transition in 8-state assignment engine", "tags": ["Assignments"]}},
        "/api/mentor/assignments/{id}/evaluate/": {"post": {"summary": "Record immutable Evaluation (0-100 score, Completed or Revision Required)", "tags": ["Assignments"]}},
        "/api/mentor/extensions/": {"get": {"summary": "List deadline extension requests", "tags": ["Extensions"]}},
        "/api/mentor/extensions/{id}/respond/": {"post": {"summary": "Approve (revise due_date) or reject extension request", "tags": ["Extensions"]}},
        "/api/mentor/presentations/": {
            "get": {"summary": "List scheduled presentations", "tags": ["Presentations"]},
            "post": {"summary": "Schedule presentation with Google Meet link", "tags": ["Presentations"]},
        },

        # Intern Module
        "/api/intern/profile/": {"get": {"summary": "Intern profile, periods, assignments, extensions, presentations & notes", "tags": ["Intern"]}},
        "/api/intern/assignments/": {"get": {"summary": "List intern's own project assignments", "tags": ["Intern"]}},
        "/api/intern/assignments/{id}/submit/": {"post": {"summary": "Upload append-only versioned Submission (v1, v2, ...)", "tags": ["Intern"]}},
        "/api/intern/extensions/": {"post": {"summary": "Request deadline extension with reason & requested_date", "tags": ["Intern"]}},
        "/api/intern/presentations/": {"get": {"summary": "List intern's own scheduled presentations", "tags": ["Intern"]}},
        "/api/intern/certificate/": {"get": {"summary": "List intern's own certificates (all per-period BEAT certificates)", "tags": ["Intern"]}},

        # Private Authorised File Downloads (Rule 10)
        "/api/projects/{id}/instruction-pdf/": {"get": {"summary": "Authorised download of Project instruction PDF", "tags": ["Private Files"]}},
        "/api/projects/{id}/dataset/": {"get": {"summary": "Authorised download of Project dataset file", "tags": ["Private Files"]}},
        "/api/submissions/{id}/download/": {"get": {"summary": "Authorised download of Intern submission file", "tags": ["Private Files"]}},

        # Notifications & Scheduler
        "/api/notifications/": {"get": {"summary": "Per-user Notification Centre history (is_read, type, q filters)", "tags": ["Notifications"]}},
        "/api/notifications/unread-count/": {"get": {"summary": "Per-user unread notification count", "tags": ["Notifications"]}},
        "/api/notifications/{id}/mark-read/": {"post": {"summary": "Mark notification read", "tags": ["Notifications"]}},
        "/api/notifications/{id}/mark-unread/": {"post": {"summary": "Mark notification unread", "tags": ["Notifications"]}},
        "/api/notifications/mark-all-read/": {"post": {"summary": "Mark all user notifications read", "tags": ["Notifications"]}},
        "/api/reminders/check/": {"post": {"summary": "Run 09:00 AM daily deadline reminder & overdue sweep (Asia/Kolkata)", "tags": ["Scheduler"]}},

        # Attendance
        "/api/attendance/": {"get": {"summary": "List attendance records (role-scoped; filters: role, user, date_from, date_to)", "tags": ["Attendance"]}},
        "/api/attendance/today/": {"get": {"summary": "Live active session & today's attendance summary", "tags": ["Attendance"]}},
        "/api/attendance/punch-in/": {"post": {"summary": "Server-timestamped Punch In (role config flag enforced)", "tags": ["Attendance"]}},
        "/api/attendance/punch-out/": {"post": {"summary": "Server-timestamped Punch Out (overnight-safe duration calc)", "tags": ["Attendance"]}},
        "/api/attendance/report/": {"get": {"summary": "HR/Admin Daily & Monthly summary attendance report", "tags": ["Attendance"]}},
        "/api/attendance/export/": {"get": {"summary": "HR/Admin attendance CSV / Excel export", "tags": ["Attendance"]}},
        "/api/attendance/{id}/correct/": {"post": {"summary": "HR/Admin manual attendance correction with mandatory reason & audit log", "tags": ["Attendance"]}},
        "/api/attendance/check-forgotten/": {"post": {"summary": "Flag or auto-close forgotten open attendance sessions", "tags": ["Attendance"]}},
    },
}


class OpenAPISchemaView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return JsonResponse(OPENAPI_SPEC)


class SwaggerDocsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        html = """<!DOCTYPE html>
<html lang="en">
<head>
  <title>Beat Internship Portal - Swagger API Docs</title>
  <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css" />
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
  <script>
    window.onload = () => {
      SwaggerUIBundle({ url: '/api/schema/', dom_id: '#swagger-ui' });
    };
  </script>
</body>
</html>"""
        return HttpResponse(html, content_type="text/html")
