# Internship Management Portal – Implementation Progress

This file tracks phase-by-phase progress following the strict engineering methodology:
1) Write a short plan → 2) Implement → 3) Write and run tests → 4) Update `/docs/PROGRESS.md` and `/docs/TRACEABILITY.md` → 5) Summarise what is done and verified, then STOP and wait for `"proceed"`.

---

## Phase 0 – Foundation (`COMPLETED & VERIFIED`)

### Plan & Scope
- Scaffold and verify `backend/`, `frontend/`, and `docs/` with environment config, linting (`oxlint`), formatting, and test runners (`manage.py test`).
- Author `/docs/DATA_MODEL.md` with Mermaid ERD and schema specification for all 23 canonical entities:
  `User(role)`, `InternProfile`, `Department`, `SourceOption`, `InternshipStructure`, `Internship`, `InternshipPeriod`, `MentorAssignment`, `Project(duration_value, duration_unit)`, `ProjectAssignment`, `Submission`, `Evaluation`, `ExtensionRequest`, `Presentation`, `MentorNote`, `CertificateRequest`, `Certificate`, `CertificateTemplate`, `Notification`, `EmailLog`, `ActivityLog`, `AttendanceRecord`, `SiteSetting(logo)`.
- Expand `backend/portal/models.py` with all Phase 0 entities and apply migration `0009_sourceoption_notification_event_id_and_more.py`.
- Verify app shell: layout (`Navbar`, `Sidebar`, `DashboardLayout`), routing (`App.jsx`), Axios API client (`api/client.js`), error handling, and role-based route guards (`ProtectedRoute.jsx`).
- Implement WCAG AA design system foundation (`16px` minimum body text, high-contrast slate typography, reusable `DataTable`, `FormField`, `StatusBadge` in `frontend/src/components/DesignSystem.jsx`, and a single swappable `Logo` component in `frontend/src/components/Logo.jsx`).
- Update idempotent seed script (`python manage.py seed_data`) to create one user per role (`ADMIN`, `HR`, `MENTOR`, `INTERN`), six canonical departments, canonical source options (`Direct DatGUC`, `BEAT`), `InternshipStructure` rows, `SiteSetting(logo)`, and `CertificateTemplate`.

### Verification Results
- **Database Migration**: `Applying portal.0009_sourceoption_notification_event_id_and_more... OK`
- **Seed Script**: `python manage.py seed_data` executed cleanly and idempotently.
- **Backend Smoke & Invariant Tests**: `test_phase0_foundation_models_seed_and_invariants_smoke` (and all 9 test suites in `portal/tests.py`) passed (`OK`).
- **Frontend Linting & Build**: `npm run lint` (`0 errors`) and `npm run build` (`✓ built in 1.94s`).

---

## Phase 1 – Auth and Admin (`COMPLETED & VERIFIED`)

### Plan & Scope
- **Email/Username + Password Login, Forced First-Login Password Change & Login Rate Limiting**:
  - `PortalLoginView` (`/api/auth/login/`) accepts email or username, enforces 5-attempt / 5-minute lockout (`429 Too Many Requests`), checks account active status (`403 Forbidden`), returns JWT tokens + `must_change_password` flag, and writes `USER_LOGIN` to `ActivityLog`.
  - `ChangePasswordView` (`/api/auth/change-password/`) enforces minimum length, blocks reusing the temporary initial password, clears `must_change_password`, and writes `PASSWORD_CHANGED` to `ActivityLog`.
- **Reusable Permission Classes & Frontend Guards**:
  - Backend: `IsAdminUserRole`, `IsHR`, `IsMentor`, `IsHROrMentor`, `IsIntern` in `backend/portal/views.py`.
  - Frontend: `ProtectedRoute.jsx` enforcing role-scoped path guards (`/admin/*`, `/hr/*`, `/mentor/*`, `/intern/*`) and redirecting any user with `must_change_password=True` to `/change-password`.
- **ADM-03 (HR & Mentor Staff Management; Admin Cannot Create Interns)**:
  - `AdminStaffView` (`/api/admin/staff/`) and `AdminStaff.jsx` allow Admin to create, edit, activate, and deactivate HR Manager and Mentor accounts.
  - Admin is explicitly blocked from creating `INTERN` accounts on both `/api/admin/staff/` (`400`) and `/api/hr/interns/` (`403`).
- **ADM-04 (Cross-Mentor Access Grants)**:
  - `AdminGrantsView` (`/api/admin/grants/`) and `AdminGrants.jsx` allow Admin to authorise a grantee Mentor to view another owner Mentor's interns and revoke grants.
- **ADM-08 (Admin-Managed Lists: Departments & Source Options)**:
  - `AdminDepartmentViewSet` (`/api/admin/departments/`) and `AdminSourceOptionViewSet` (`/api/admin/sources/`, `/api/sources/`) + `AdminCatalogs.jsx` (`/admin/catalogs`) provide full Admin CRUD over `Department` and `SourceOption` catalogs while allowing authenticated read access for dropdowns.
- **ADM-11 (Activity Log Writer + Admin Log Viewer with Filters)**:
  - `record_activity_log()` writes immutable `ActivityLog` rows for all state-changing actions.
  - `AdminActivityLogsView` (`/api/admin/logs/?q=&role=&action=&entity_type=`) and `AdminLogs.jsx` provide structured filtering by search query, actor role, action type, and entity type.

### Verification Results
- **Automated Tests (`test_phase1_auth_rbac_and_admin_governance_module` & `test_rbac_enforcement_across_roles`)**: `Ran 2 tests in 5.216s — OK`, verifying:
  - Full permission matrix per role (`403 Forbidden` for non-Admin roles on Admin endpoints).
  - Interns not creatable by Admin (`ADM-03` verified on both `/api/admin/staff/` and `/api/hr/interns/`).
  - Forced password change on first login (`must_change_password=True` -> `/api/auth/change-password/` -> `must_change_password=False`).
  - Login rate limiting (`429 Too Many Requests` after 5 failed attempts).
  - Cross-mentor grant creation, listing, and revocation (`ADM-04`).
  - Admin-managed Departments and Source Options CRUD & RBAC (`ADM-08`).
  - ActivityLog writing and server-side filtering (`ADM-11`).
- **Frontend Production Build**: `npm run build` succeeded (`0 errors`, `✓ built in 819ms`).

---

## Phase 2 – HR: Interns, Allocation, Mentor Assignment (`COMPLETED & VERIFIED`)

### Plan & Scope
- **Create Intern Form (`HR-10` to `HR-13`)**:
  - Updated `InternsList.jsx` and `InternCreateSerializer` to capture `Full Name`, `Phone 1 (Primary)`, `Phone 2 (Optional)`, `Email (unique)`, `Address`, `Educational Qualification / Course`, `Department` (`HR Analytics`, `Data Analytics`, `Data Science`, `Financial Analytics`, `Healthcare Analytics`, `Other`), and `Source` (`Direct DatGUC`, `BEAT`; configurable via `SourceOption`).
  - Automatically generates intern login account (`email` / `firstname.lastname` login support), hashed temporary initial password, welcome `Notification` + `EmailLog` (`send_notification_and_email`), and `must_change_password=True` on first login.
- **Interns Table with Department, Source, Filter, Search & Sort (`HR-20`)**:
  - Added server-side sorting (`?ordering=name|-name|department|-department|source|-source|start_date|-start_date`) on `/api/hr/interns/` and client-side sort selector (`Name A→Z`, `Name Z→A`, `Dept A→Z`, `Source`, `Newest Start`, `Oldest Start`) in `InternsList.jsx` alongside Department and Source columns and filter dropdowns.
- **Data-Driven Allocation Service (`HR-14` to `HR-19`)**:
  - `allocate_internship_periods_for_intern()` in `backend/portal/intern_import_service.py`:
    - `IF department == 'Data Analytics' AND source == 'BEAT'` -> 4 months total, split into 4 consecutive 1-month `InternshipPeriod` records (`Internship 1..4`) with zero overlaps or gaps, handling February, leap years, and month-end dates (`2028-01-31` -> `2028-02-29` etc.).
    - `ELSE` -> data-driven lookup from `InternshipStructure`.
    - `can_regenerate_periods_for_intern()`: Editing `department` or `source` regenerates periods only if none has started (`status == 'Not Started'`); if any period has started, blocks with HTTP `400` and a clear message.
- **Mentor Assignment & Reassignment (`HR-21` to `HR-23`)**:
  - `POST /api/hr/interns/<id>/assign-mentor/` assigns or reassigns mentors with no upper cap, updates `MentorAssignment` history, automatically updates `mentor.assigned_intern_count`, notifies both intern and mentor (`EmailLog` + `Notification`), and writes `MENTOR_ASSIGNED` / `MENTOR_REASSIGNED` to `ActivityLog`.

### Verification Results
- **Automated Test Suite (`test_phase2_hr_intern_registration_allocation_and_mentor_reassignment`)**: `Ran 1 test in 1.631s — OK`, verifying:
  - Intern registration with `phone`, `phone2`, `address`, `education_qualification`, `department`, `source`, welcome `EmailLog` & `Notification`, `InternProfile`, and `Internship` creation.
  - Leap-year month-end 4-period BEAT Data Analytics allocation (`2028-01-31` start date) with zero gaps or overlaps.
  - Duplicate email rejection (`400 Bad Request`).
  - Period regeneration when editing `department`/`source` before any period starts (`4 periods -> 1 period -> 4 periods`), and blocking (`400 Bad Request`) once Period 1 is `Ongoing`.
  - Filtering and sorting on `/api/hr/interns/?department=Data Analytics&source=BEAT&ordering=name`.
  - Mentor assignment and reassignment updating `assigned_intern_count` and writing `INTERN_CREATED`, `MENTOR_ASSIGNED`, and `MENTOR_REASSIGNED` to `ActivityLog`.
- **Frontend Production Build**: `npm run build` succeeded (`0 errors`, `✓ built in 684ms`).

---

## Phase 3 – Mentor: Projects and Assignments (`COMPLETED & VERIFIED`)

### Plan & Scope
- **Reusable Projects with `duration_value` + `duration_unit`, Multi-Select Tools & PDF-Only Instruction Validation**:
  - Updated `ProjectSerializer` (`backend/portal/serializers.py`) and `MentorProjects.jsx` (`frontend/src/pages/mentor/MentorProjects.jsx`) to capture `Title`, `Department`, `duration_value` (number) + `duration_unit` (`DAYS`, `WEEKS`, `MONTHS`), multi-select `tools_used` (`Excel`, `SQL`, `Power BI`, `Tableau`, `Python`, `Other`), `instructions`, `data_source_type` (`DATABASE`, `API`, `FILE`, `TEXT`), `data_source_description`, `data_source_file`, and PDF-only `instruction_pdf` validation (`validate_instruction_pdf`).
- **Project Ownership Permissions**:
  - Enforced creator-only edit and delete permissions in `MentorProjectsViewSet.update` and `destroy` (`403 Forbidden` if a mentor attempts to edit or delete another mentor's project).
- **"My Interns" Scoped Roster + Cross-Mentor Exceptions + `MEN-11` & `MEN-12` Profile**:
  - `MentorInternsView` (`backend/portal/views.py`) and `MentorInterns.jsx` (`frontend/src/pages/mentor/MentorInterns.jsx`) use `get_authorized_owner_mentor_ids(mentor)` to scope the intern roster to directly assigned interns plus Admin-granted cross-mentor exceptions (`MentorAssignment.is_cross_mentor_grant=True`).
  - Individual intern profile returns all `MEN-11` personal/academic/department/source fields and, for `Data Analytics + BEAT` (`MEN-12`), all 4 allocated `InternshipPeriod` rows with their start/end dates and statuses.
- **Assign Project to Intern with Default Due Date & `MEN-16` Period Boundary Validation**:
  - Added `internship_period` FK to `ProjectAssignment` (migration `0010_projectassignment_internship_period.py`).
  - `MentorAssignmentsViewSet.create` and `MentorAssignments.jsx` auto-compute default `due_date = assigned_date + project duration` (`calculate_default_due_date`), validate `assigned_date` and `due_date` against the selected `InternshipPeriod` start/end dates (`MEN-16`), and support assigning the same project to many interns and many projects to the same intern.
- **8-State Assignment Status Engine & Scheduled Overdue Job**:
  - Added `VALID_ASSIGNMENT_STATUS_TRANSITIONS` and `POST /api/mentor/assignments/<id>/transition-status/` enforcing valid transitions across `ASSIGNED`, `IN_PROGRESS`, `SUBMITTED`, `UNDER_REVIEW`, `REVISION_REQUIRED`, `RESUBMITTED`, `COMPLETED`, and `OVERDUE`.
  - Verified scheduled task `send_daily_deadline_reminders()` (`backend/portal/tasks.py`) automatically transitions past-due active assignments to `OVERDUE`.

### Verification Results
- **Automated Test Suite (`test_phase3_mentor_projects_ownership_multi_assign_status_engine_and_due_date_validation`)**: `Ran 1 test in 1.568s — OK`, verifying:
  - Non-PDF instruction upload rejection (`400 Bad Request`).
  - Reusable project creation with `duration_value=2, duration_unit='WEEKS'` (`2 Weeks`) and `duration_value=1, duration_unit='MONTHS'` (`1 Month`).
  - Creator ownership enforcement (`403 Forbidden` when another mentor edits/deletes; `200 OK` when creator edits).
  - Scoped `My Interns` roster + cross-mentor access grant visibility + `MEN-11` & `MEN-12` 4-period profile response.
  - `MEN-16` period date validation (`400 Bad Request` when `due_date` exceeds Period 1 `end_date`) and automatic default `due_date = assigned_date + project duration`.
  - Multi-assignment (same project to multiple interns; multiple projects to the same intern).
  - Status transition engine (blocking invalid `ASSIGNED -> COMPLETED` jump with `400`, allowing full valid lifecycle) and scheduled `OVERDUE` sweep.
- **Frontend Production Build**: `npm run build` succeeded (`0 errors`, `✓ built in 731ms`).

---

## Phase 4 – Intern and Mentor Delivery Workflow (`COMPLETED & VERIFIED`)

### Plan & Scope
- **Intern Profile & Assigned Projects (`INT-01`, `INT-02`)**:
  - Updated `InternProfileView` (`/api/intern/profile/`) and `InternDashboard.jsx` to display the intern's personal profile, `Department`, `Source`, allocated `InternshipPeriod` rows (`Internship 1..4`), assigned projects with duration, and dated `MentorNote` observations.
- **Append-Only Submission History & Revision Loop (`Rule 2`, `INT-02`, `MEN-04`)**:
  - Added `SubmissionSerializer` and `EvaluationSerializer` in `backend/portal/serializers.py` and embedded `submissions` and `evaluations` inside `ProjectAssignmentSerializer`.
  - Updated `InternAssignmentsViewSet.submit` (`POST /api/intern/assignments/<id>/submit/`) so every upload/resubmission creates a new `Submission` row (`version = 1, 2, ...`) without overwriting previous versions, transitioning status to `SUBMITTED` on v1 and `RESUBMITTED` on subsequent versions.
  - Updated `MentorAssignmentsViewSet.evaluate` (`POST /api/mentor/assignments/<id>/evaluate/`) to validate score bounds (`0 <= score <= 100`), create an immutable `Evaluation` row linked to the latest `Submission`, and transition status to `COMPLETED` or `REVISION_REQUIRED` with feedback.
  - Updated `InternProjects.jsx` to display the full append-only submission version history (`v1, v2, ...`) and evaluation feedback.
- **Extension Requests (`INT-03`, `MEN-05`)**:
  - Intern submits reason and `requested_date` (`POST /api/intern/extensions/`); Mentor approves (with optional `revised_due_date`) or rejects (`POST /api/mentor/extensions/<id>/respond/`), automatically updating `assignment.due_date` and displaying `PENDING` / `APPROVED` / `REJECTED` history in `InternProjects.jsx`.
- **Presentations (`INT-04`, `MEN-06`)**:
  - Mentor schedules, reschedules, or cancels presentations (`MentorPresentationsViewSet`) with project, intern, date, time, and Google Meet link; updates automatically appear in the intern's profile and `/intern/presentations`.
- **Dated Mentor Notes (`Rule 6`, `MEN-07`, `INT-04`)**:
  - Added `MentorInternNotesView` (`GET/POST /api/mentor/interns/<id>/notes/`) creating individual dated `MentorNote` rows visible to both the mentor and the intern.
- **Activity Logs (`Rule 7`)**:
  - Recorded `PROJECT_SUBMITTED`, `PROJECT_RESUBMITTED`, `ASSIGNMENT_REVISION_REQUESTED`, `ASSIGNMENT_EVALUATED_COMPLETED`, `EXTENSION_REQUESTED`, `EXTENSION_REQUEST_APPROVED`, `PRESENTATION_SCHEDULED`, `PRESENTATION_RESCHEDULED`, `PRESENTATION_CANCELLED`, and `MENTOR_NOTE_ADDED`.

### Verification Results
- **Automated Test Suite (`test_phase4_intern_mentor_delivery_workflow_append_only_submissions_extensions_presentations_and_notes`)**: `Ran 1 test in 1.381s — OK`, verifying:
  - Resubmission (`v2`) never overwrites `v1` (both versions preserved with their distinct notes and files).
  - Score bounds (`-5` and `105` rejected with `400 Bad Request`; `72.0` and `96.5` accepted with 2 `Evaluation` rows preserved).
  - Extension approval updates `assignment.due_date` and is visible in the intern's extension history.
  - Presentation schedule, reschedule, and cancellation reflect immediately in the intern's profile.
  - Two dated `MentorNote` rows are stored as separate records and returned in `/api/intern/profile/`.
  - Strict intern data isolation (an intern cannot view, submit to, or request extensions on another intern's assignment).
  - All 10 Phase 4 `ActivityLog` action types verified.
- **Frontend Production Build**: `npm run build` succeeded (`0 errors`, `✓ built in 689ms`).

---

## Phase 5 – Completion and Certificates (`COMPLETED & VERIFIED`)

### Plan & Scope
- **Mentor-Only Completion & BEAT Per-Period Certificates (`Rule 3`, `MEN-26`)**:
  - Updated `Certificate`, `CertificateRequest`, and `InternshipPeriod` in `backend/portal/models.py` (migration `0011_certificate_completed_by_mentor_and_more.py`) to link certificates and requests directly to `internship_period`, recording `start_date`, `end_date`, `completion_date`, and `completed_by_mentor`.
  - Enforced the 6-state internship / period status machine (`Not Started`, `Ongoing`, `Completed`, `Certificate Pending`, `Certificate Approved`, `Certificate Rejected`).
  - Updated `MentorInternsView.post` (`/api/mentor/interns/<id>/complete-internship/` with optional `period_id`) and added `InternshipPeriodViewSet.complete_period` (`/api/internship-periods/<id>/complete/`) via shared helper `complete_internship_or_period_for_mentor()`.
  - Enforced Rule 3 & Rule 5: Project completion never auto-completes an internship, and `InternCertificateView.post` blocks intern self-requests (`403 Forbidden`).
- **Idempotent `CertificateRequest` Creation & HR Approve / Reject Workflow (`Rule 5`, `HR-24..28`)**:
  - Duplicate prevention rejects (`400 Bad Request`) any attempt to complete or re-request a period/internship that already has a `PENDING` or `APPROVED` certificate; rejected requests record `rejection_reason`, update status to `Certificate Rejected`, notify the intern, and allow Mentor re-completion after feedback is addressed.
  - Updated `HRCertificatesViewSet.approve` and `reject` to transition `CertificateRequest`, `InternshipPeriod.status`, and `Internship.status`, write `CERTIFICATE_APPROVED` / `CERTIFICATE_REJECTED` to `ActivityLog`, and send de-duplicated `Notification` + `EmailLog` records.
- **Admin-Configurable Template PDF Generation & Private Authorised Download (`ADM-09`, `INT-05`, `Rule 10`)**:
  - Upgraded `generate_certificate_pdf()` in `backend/portal/services.py` to render the Admin-configured `CertificateTemplate` (`organisation`, `program_title`, `body_text`, `signatory_name`, `signatory_title`, `accent_color`), intern name, period title (`Internship 1..4` for BEAT 4-month interns), start/end dates, completion/issue dates, approving mentor, and unique per-period certificate ID (`CERT-YYYYMMDD-P<N>-XXXXXX`).
  - Registered `/api/certificates/<id>/download/` and `/api/hr/certificates/<id>/download/` with strict server-side RBAC (intern owns certificate, mentor owns intern, or HR/Admin).
- **Frontend UI Updates**:
  - `MentorInterns.jsx`: Added per-period **"Mark Period Completed & Request Certificate"** actions inside the Allocated Internship Periods panel.
  - `CertificatesList.jsx`: Added `Internship Period & Dates` and `Mentor & Projects` columns; exposed `/admin/certificates` route and sidebar link for Admin alongside HR.
  - `InternCertificate.jsx` & `certificatePdf.js`: Displays all allocated periods and multi-period certificates (supporting all 4 BEAT certificates), removes manual intern self-request, and downloads verified PDFs from the authorised private backend endpoint.

### Verification Results
- **Phase 5 Automated Test (`test_phase5_internship_completion_per_period_certificates_template_pdf_and_duplicate_prevention`)**: `Ran 1 test in 2.107s — OK`, verifying:
  - Rule 3: Project completion never auto-completes an internship or creates a certificate request.
  - Intern cannot self-request a certificate (`403`) or download another intern's certificate (`403`).
  - BEAT 4-month intern Period 1 & Period 2 separate completions, duplicate prevention (`400`), HR rejection with reason + intern notification + Mentor re-completion path.
  - Admin `CertificateTemplate` customisation & Admin access to certificate records.
  - HR approval generating 2 distinct per-period PDFs (`-P1-`, `-P2-`), updating period statuses to `Certificate Approved`, sending `EmailLog` + `Notification`, and verifying uncompressed PDF byte contents (`BEAT QUANTUM ACADEMY`, intern name, program title, signatory, period title, period start/end dates, unique certificate IDs).
  - ActivityLog audit entries (`INTERNSHIP_PERIOD_COMPLETED`, `CERTIFICATE_TEMPLATE_UPDATED`, `CERTIFICATE_APPROVED`, `CERTIFICATE_REJECTED`).
- **Full Backend Regression Suite (`py manage.py test portal -v 2`)**: `Ran 14 tests in 43.667s — OK` (zero regressions across Phases 0–5).
- **Frontend Production Build**: `npm run build` succeeded (`0 errors`, `✓ built in 1.79s`).

---

## Phase 6 – Notifications (`COMPLETED & VERIFIED`)

### Plan & Scope
- **Central Domain-Event Layer (`Rule 8`, `backend/portal/events.py` & `services.py`)**:
  - Created `DomainEventType`, `build_event_id()`, and `dispatch_domain_event()` so a single domain event creates one in-portal `Notification` and one `EmailLog` + SMTP email per unique recipient, strictly de-duplicated at both application and database layers (`unique_event_recipient_notification` and `unique_event_recipient_email_log` via migration `0012_emaillog_last_attempt_at_emaillog_retry_count_and_more.py`).
- **All FRD 5.2 Notification Triggers with Canonical Recipients (`backend/portal/views.py`)**:
  - Routed `INTERN_REGISTERED` (Intern), `MENTOR_ASSIGNED` / `MENTOR_REASSIGNED` (Intern, New Mentor, Previous Mentor), `PROJECT_ASSIGNED` (Intern), `PROJECT_SUBMITTED` / `PROJECT_RESUBMITTED` (Mentor), `EVALUATION_COMPLETED` / `REVISION_REQUIRED` (Intern), `EXTENSION_REQUESTED` (Mentor), `EXTENSION_APPROVED` / `EXTENSION_REJECTED` (Intern), `PRESENTATION_SCHEDULED` / `PRESENTATION_RESCHEDULED` / `PRESENTATION_CANCELLED` (Intern), `MENTOR_NOTE_ADDED` (Intern), `DEADLINE_REMINDER` (Intern), `ASSIGNMENT_OVERDUE` (Intern + Mentor), `INTERNSHIP_COMPLETED` (HR + Admin), and `CERTIFICATE_APPROVED` / `CERTIFICATE_REJECTED` (Intern) through `dispatch_domain_event()`.
- **Daily 09:00 AM Deadline Reminder (`Asia/Kolkata` Configurable Timezone)**:
  - Configured `PORTAL_TIMEZONE` (default `Asia/Kolkata`), `TIME_ZONE`, `CELERY_TIMEZONE`, and `CELERY_ENABLE_UTC = False` in `settings.py` and `celery.py` (`crontab(hour=9, minute=0)`).
  - Upgraded `send_daily_deadline_reminders(reference_date=None, tz_name=None)` in `backend/portal/tasks.py` and `DeadlineReminderCheckView` to evaluate each assignment's **current approved `due_date`** (automatically honoring approved extensions), de-duplicate reminders per `(assignment.id, due_date)`, and sweep overdue assignments with `ASSIGNMENT_OVERDUE` notifications.
- **Notification Centre & `EmailLog` Retry Console**:
  - Upgraded `NotificationViewSet` (`/api/notifications/`) with strict per-user scoping, `?is_read=true|false`, `?type=...`, `?q=...`, `unread-count`, `mark-read`, `mark-unread`, and `mark-all-read`.
  - Added `retry_count` and `last_attempt_at` to `EmailLog`, `retry_email_log()` in `services.py`, and `EmailLogViewSet` (`/api/admin/email-logs/` + `POST /api/admin/email-logs/<id>/retry/`) for HR and Admin.
  - Built `NotificationCenter.jsx` (`/notifications`) and `AdminEmailLogs.jsx` (`/admin/email-logs`, `/hr/email-logs`), wired into `NotificationDropdown.jsx`, `Sidebar.jsx`, and `App.jsx`.

### Verification Results
- **Phase 6 Automated Test (`test_phase6_notifications_domain_events_deadline_reminders_dedup_and_email_retry`)**: `Ran 1 test in 2.078s — OK`, verifying:
  - Default `Asia/Kolkata` timezone config and configurable timezone override.
  - Reminder fires one day before the **extended approved due date** (0 reminders on the day before the original due date; 1 reminder on the day before the extended due date).
  - Strict de-duplication (0 duplicates when re-running the reminder sweep or re-dispatching the same domain event with duplicate recipients).
  - Exact intended recipients across FRD 5.2 triggers.
  - Notification Centre per-user isolation (`404` on other users' notifications), read/unread filters, and `mark-read` / `mark-unread` / `mark-all-read`.
  - `EmailLog` `FAILED` status capture and Admin retry (`retry_count=1`, `status=SENT`, `ActivityLog` recorded).
- **Full Backend Regression Suite (`py manage.py test portal -v 2`)**: `Ran 15 tests in 45.468s — OK` (zero regressions across Phases 0–6).
- **Frontend Linting & Build**: `npm run lint` (`0 errors`) and `npm run build` (`✓ built in 1.07s`).

---

## Phase 7 – Attendance (`COMPLETED & VERIFIED`)

### Plan & Scope
- **Configurable Roles & Attendance Policy Flags (`settings.py`)**:
  - Added `ATTENDANCE_ENABLED_ROLES` (default `['HR', 'MENTOR', 'INTERN', 'ADMIN']` — Interns included pending confirmation, toggleable via config flag), `ATTENDANCE_ALLOW_MULTIPLE_SESSIONS_PER_DAY` (default `True`), `ATTENDANCE_MAX_OPEN_SESSION_HOURS` (`16`), and `ATTENDANCE_AUTO_CLOSE_FORGOTTEN_SESSIONS` (`False`).
- **Server-Side Timestamps, Single Open Session, Overnight & Forgotten Punch-Outs (`models.py`, `views.py`, `tasks.py`, `celery.py`)**:
  - Applied migration `0013_staffattendance_auto_closed_and_more.py` adding `is_flagged_missing_punch_out`, `auto_closed`, `is_manually_corrected`, `correction_reason`, `corrected_by`, `corrected_at`, and `Missed Punch Out` status to `StaffAttendance`.
  - Enforced server-side timestamps only (blocking direct `POST`/`PUT` creation/editing with `405` and ignoring client-supplied timestamps on `punch-in`/`punch-out`), strictly one open session at a time (`400` on double punch-in), no punch-out without punch-in (`400`), optional multiple sessions per day, and accurate overnight hour calculations across midnight (`is_overnight`).
  - Added Celery task `flag_or_autoclose_forgotten_attendance_sessions()` (scheduled nightly at 23:55 + triggerable via `POST /api/attendance/check-forgotten/`) to flag or auto-close stale open sessions, write `ActivityLog`, and notify the user.
- **HR/Admin Reporting, CSV Export & Audit-Logged Manual Correction**:
  - Added `GET /api/attendance/report/` (`IsHR`) with filters (`role`, `user`, `date_from`, `date_to`, `month`, `status`, `flagged`), returning **daily summaries** (summing multi-session & overnight hours per user/date), **monthly summaries** (distinct days present, total sessions, total hours), and CSV/Excel export (`GET /api/attendance/export/`).
  - Added `POST /api/attendance/<id>/correct/` (`IsHR`) enforcing a mandatory non-empty `reason` (`400` if omitted), recalculating hours, clearing forgotten flags, and writing `ATTENDANCE_MANUAL_CORRECTION` (before/after timestamps & reason) to `ActivityLog`.
- **Frontend Live Header Widget & Attendance Dashboard**:
  - Created `AttendanceHeaderWidget.jsx` embedded in `Navbar.jsx` with a live ticking elapsed timer (`HH:MM:SS`) and one-click Punch In / Punch Out from any dashboard screen.
  - Upgraded `StaffAttendance.jsx` with live timer, multi-session support, date-range/role/user filters, HR/Admin Daily & Monthly summary report tabs, server-side CSV export, forgotten punch-out sweep trigger, and Manual Correction modal.

### Verification Results
- **Phase 7 Automated Test (`test_phase7_attendance_config_flags_overnight_multi_session_report_and_manual_correction`)**: `Ran 1 test in 1.621s — OK`, verifying:
  - Role config flag (`ATTENDANCE_ENABLED_ROLES` blocking Intern with `403` when disabled; allowed by default).
  - Server-side timestamps enforced, double punch-in blocked (`400`), punch-out without punch-in blocked (`400`), and `ATTENDANCE_ALLOW_MULTIPLE_SESSIONS_PER_DAY` toggling.
  - Overnight session (`22:00` → `06:30` next day = `8.50 hrs`, `is_overnight=True`) summed with daytime session (`3.50 hrs`) for `12.00 hrs` daily total and `16.00 hrs` monthly total across 2 days.
  - Forgotten punch-out flagging (`Missed Punch Out`) and auto-close mode (`16.00 hrs`, `auto_closed=True`).
  - Role scoping (`403` for Intern/Mentor on report, export, and correction; Intern/Mentor only see their own history).
  - HR/Admin manual correction rejecting blank reason (`400`) and audit-logging valid corrections (`ATTENDANCE_MANUAL_CORRECTION`).
- **Full Backend Regression Suite (`py manage.py test portal -v 2`)**: `Ran 16 tests in 47.615s — OK` (zero regressions across Phases 0–7).
- **Frontend Linting & Build**: `npm run lint` (`0 errors`) and `npm run build` (`✓ built in 1.06s`).

---

## Phase 8 – Dashboards and Structure (`COMPLETED & VERIFIED`)

### Plan & Scope
- **Admin, HR & Mentor Dashboards (`backend/portal/views.py`, `frontend/src/components/DashboardCharts.jsx`)**:
  - Added shared analytics builder `_build_org_dashboard_breakdowns()` returning `mentor_distribution`, `department_breakdown`, `source_breakdown`, `status_breakdown`, `attendance_today`, and `completion_stats`.
  - Upgraded `AdminDashboardView` (`/api/admin/dashboard/`) and `HRDashboardView` (`/api/hr/dashboard/`) with every required KPI, HR pending certification section, mentor-wise intern distribution, department & source breakdowns, and today's attendance summary.
  - Hardened `MentorDashboardView` (`/api/mentor/dashboard/`) to be **strictly scoped to the mentor's own assigned interns** (`assigned_mentor=mentor`) across KPIs, completion stats, department/source breakdowns, and today's attendance summary.
- **Internship Structure Page & Role Permissions (`views.py`, `serializers.py`, `HRInternshipStructure.jsx`)**:
  - Enforced strict RBAC on `InternshipStructureViewSet`: **Admin** full CRUD (`GET`, `POST`, `PATCH`, `DELETE`), **HR** view & edit (`GET`, `PATCH`; `POST`/`DELETE` blocked with `403`), **Mentor/Intern** read-only (`GET`; `POST`/`PATCH`/`DELETE` blocked with `403`), with `ActivityLog` entries on create/update/delete.
  - Expanded `InternshipStructureSerializer` with `display_duration` (`4 Months (4 × 1-Month)` for `Data Analytics + BEAT`), `planned_projects_count`, `actual_projects_count` (actual vs. planned project comparison), and `active_interns_count`, feeding Phase 2 allocation dynamically.
- **Completion & Distribution Charts**:
  - Created reusable SVG `DonutChart`, `HorizontalBarChart`, and `AttendanceTodayStrip` in `frontend/src/components/DashboardCharts.jsx` and integrated them across `AdminDashboard.jsx`, `HRDashboard.jsx`, and `MentorDashboard.jsx`.
  - Updated `HRInternshipStructure.jsx` with role-aware Add/Edit/Delete controls, `4 Months (4 × 1-Month)` display, and an **Actual vs Planned** progress bar column.

### Verification Results
- **Phase 8 Automated Test (`test_phase8_dashboards_kpi_counts_mentor_scoping_and_structure_crud_permissions`)**: `Ran 1 test in 4.103s — OK`, verifying:
  - Exact Admin, HR, and Mentor KPI counts, HR pending certification section, mentor-wise distribution, department/source breakdowns, and today's attendance summary.
  - Strict Mentor dashboard scoping (zero leakage between Mentor 1 and Mentor 2).
  - All 6 canonical departments seeded, `Data Analytics + BEAT` displaying `4 Months (4 × 1-Month)`, accurate actual vs. planned project counts, full RBAC CRUD matrix (Admin full CRUD, HR view+edit only, Mentor/Intern read-only), and edited structure feeding Phase 2 allocation.
- **Full Backend Regression Suite (`py manage.py test portal -v 2`)**: `Ran 17 tests in 77.323s — OK` (zero regressions across Phases 0–8).
- **Frontend Linting & Build**: `npm run lint` (`0 errors`) and `npm run build` (`✓ built in 1.10s`).

---

## Phase 9 – UI Polish and Branding (`COMPLETED & VERIFIED`)

### Plan & Scope
- **Full-Stack Logo Branding (`/assets/logo.*`, Header, Login, Favicon, Branded HTML Emails, Certificate PDFs, Admin Settings)**:
  - Inspected `/assets/logo.*`: not yet present; created `assets/README.md` documenting exact drop-in path (`c:\intern\assets\logo.{png,svg,webp,jpg}`) while retaining `/beat-logo.png` placeholder.
  - Added `find_dropin_assets_logo()`, `resolve_portal_branding()`, `_load_logo_image_reader()`, and `_build_branded_html_email()` in `backend/portal/services.py` so the active logo (Admin upload > `/assets/logo.*` > `/beat-logo.png`) automatically propagates to Header, Login, Favicon (`ThemeContext.jsx`), branded HTML emails (`send_notification_and_email`), and Certificate PDFs (`generate_certificate_pdf` embedding ReportLab XObject image).
  - Added `sync_branding_to_site_setting()` in `backend/portal/views.py` so Admin updates/resets sync `WebsiteBranding` and `SiteSetting(key='site_logo')` and log to `ActivityLog`.
- **WCAG AA Readability & Accessibility Audit Polish**:
  - Updated `frontend/src/index.css`: enforced `16px` minimum body text, eliminated light-grey-on-white (`text-gray-300/400/500`, `text-slate-300/400/500`, `text-emerald-600`, `text-amber-600` darkened to ≥ 4.5:1 contrast), added global zebra striping on all tables (`tbody tr:nth-child(even)`), and added high-visibility `:focus-visible` keyboard focus outlines.
  - Upgraded `Login.jsx`, `Logo.jsx`, `Modal.jsx`, `Navbar.jsx`, `NotificationDropdown.jsx`, `App.jsx`, `index.html`, and `public/robots.txt` with `<main id="main-content">`, Skip-to-main-content link, `<label htmlFor>`, explicit `width`/`height` on logo images, `role="dialog" aria-modal="true"`, `aria-label` on icon buttons, `<meta name="description">`, and valid `robots.txt`.
- **Reusable Feedback & State Primitives**:
  - Expanded `DesignSystem.jsx` with `LoadingState`, `EmptyState`, `ErrorState`, and `ConfirmDialog`, and created global `ToastProvider` / `useToast` (`frontend/src/context/ToastContext.jsx`).

### Verification Results
- **Lighthouse Audit (Before → After)** (`docs/lighthouse-before.json` → `docs/lighthouse-after.json`):
  - **Accessibility**: `90` → `100` (`color-contrast`: `0 → 1`, `landmark-one-main`: `0 → 1`)
  - **SEO**: `83` → `100` (`meta-description`: `0 → 1`, `robots-txt`: `0 → 1`)
  - **Performance**: `99` → `99` (`unsized-images`: `0.5 → 1`)
  - **Best Practices**: `96` → `96`
- **Phase 9 Automated Test (`test_phase9_branding_logo_emails_certificate_pdf_and_admin_sync`)**: `Ran 1 test in 1.667s — OK`, verifying placeholder fallback metadata, Admin logo upload syncing `WebsiteBranding` + `SiteSetting`, branded HTML email containing the active logo & site name, and embedded logo image (`/Subtype /Image`) inside the verified Certificate PDF.
- **Full Backend Regression Suite (`py manage.py test portal -v 2`)**: `Ran 18 tests in 50.886s — OK` (zero regressions across Phases 0–9).
- **Frontend Linting & Build**: `npm run lint` (`0 errors`) and `npm run build` (`✓ built in 1.48s`).

---

## Phase 10 – Hardening (`COMPLETED & VERIFIED`)

### Plan & Scope
- **Security Hardening & Production Settings (`settings_production.py`, `urls.py`, `views.py`, `serializers.py`)**:
  - Created `backend/internship_backend/settings_production.py` enforcing `DEBUG=False`, mandatory non-default `SECRET_KEY`, PostgreSQL, Redis, SMTP via env, strict `CORS_ALLOWED_ORIGINS`/`CSRF_TRUSTED_ORIGINS`, HTTPS/HSTS, `HttpOnly`/`Secure` cookies, and `X_FRAME_OPTIONS='DENY'`; updated `backend/.env.example`.
  - Removed public `/media/` direct serving for private folders (`certificates/`, `project_submissions/`, `project_instructions/`, `project_datasets/`) and added private RBAC download endpoints: `GET /api/projects/<id>/instruction-pdf/`, `GET /api/projects/<id>/dataset/`, and `GET /api/submissions/<id>/download/` with `X-Content-Type-Options: nosniff`.
  - Hardened file upload validation (`%PDF` magic-byte check, 25 MB limit, executable/script extension blocklist) and enabled email or username login on `PortalLoginView`.
- **Pagination, Composite DB Indexes & N+1 Optimization (`pagination.py`, `models.py`, `0014`, `serializers.py`, `views.py`)**:
  - Added `OptionalPageNumberPagination` (`?page=` / `?page_size=`) in `backend/portal/pagination.py`.
  - Applied migration `0014_certificate_idx_cert_intern_status_and_more.py` adding 6 composite indexes on `ProjectAssignment`, `Certificate`, and `Notification`.
  - Eliminated N+1 queries on `MentorAssignmentsViewSet` & `InternAssignmentsViewSet` using `select_related` + `prefetch_related` and prefetched cache lengths in `ProjectSerializer` & `ProjectAssignmentSerializer`.
- **Containerization, Deployment & Complete Documentation**:
  - Created `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx.conf`, and root `docker-compose.yml` (PostgreSQL 16, Redis 7, Gunicorn `web`, `celery_worker`, `celery_beat`, Nginx `frontend`).
  - Updated `backend/portal/openapi.py` (OpenAPI 3.0.3 covering all Phases 0–10 endpoints), root `README.md`, `docs/USER_GUIDE.md`, `docs/DEPLOYMENT_AND_BACKUP.md`, and completed `docs/TRACEABILITY.md`.

### Verification Results
- **Phase 10 Automated Suites (`3 tests in 6.344s — OK`)**:
  - `test_phase10_security_full_rbac_matrix_file_acl_uploads_sqli_xss_and_ratelimit`: Verified 110 RBAC checks (22 endpoints × 5 roles), private file ACLs (`401`/`403`/`200`), forged PDF & `.exe`/`.js` upload rejection (`400`), parameterized SQLi safety, HTML-escaped XSS defense, and `429` login rate limiting.
  - `test_phase10_e2e_workflows_a_to_d_including_beat_4x1m_four_certificates`: End-to-end verification of Workflows A–D including Admin governance, HR BEAT Data Analytics registration & 4×1-month allocation, first-login password change, append-only resubmission + extension + 09:00 AM reminder + attendance, and Mentor/HR completion & approval of **all 4 separate 1-month certificates** (`-P1-` through `-P4-`) with PDF content verification.
  - `test_phase10_pagination_and_n_plus_1_query_efficiency`: Verified optional `?page=&page_size=` pagination and bounded SQL query count (`<= 12` queries for 8 assignments with nested submissions & evaluations).
- **Full Backend Regression Suite (`py manage.py test portal -v 2`)**: `Ran 21 tests in 51.298s — OK` (zero regressions across Phases 0–10).
- **Frontend Linting & Build**: `npm run lint` (`0 errors`) and `npm run build` (`✓ built in 1.48s`).










