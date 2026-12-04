# Requirement Traceability Matrix (`ADM-01..12`, `HR-01..30`, `MEN-01..34`, `INT-01..21`)

Complete 1-to-1 end-to-end mapping of every requirement ID across all **4 User-Role Modules** (**Admin**, **HR Manager**, **Mentor**, **Intern**), **Cross-Module Rules**, and **Immutable Architectural Invariants (`INV-01..10`)** to implementation code and passing automated tests.

---

## Module 1: ADMIN (`ADM-01` .. `ADM-12`)

| ID | Requirement Summary | Implementation Code | Automated Test(s) | Status |
|---|---|---|---|---|
| **ADM-01** | Unrestricted access to all modules, dashboards, reports, projects, intern profiles, submissions, evaluations, and certificates | `backend/portal/views.py` (`IsAdminUserRole`, `IsHR`, `IsMentor`, `IsHROrMentor` admin bypass), `frontend/src/App.jsx`, `frontend/src/components/Sidebar.jsx` | `test_phase10_security_full_rbac_matrix_file_acl_uploads_sqli_xss_and_ratelimit`, `test_rbac_enforcement_across_roles` | Verified |
| **ADM-02** | Create, view, edit, activate, deactivate HR Managers & Mentors | `backend/portal/views.py` (`AdminStaffView`), `frontend/src/pages/admin/AdminStaff.jsx` | `test_phase1_auth_rbac_and_admin_governance_module` | Verified |
| **ADM-03** | Admin shall not create Intern accounts (Interns created only through HR registration) | `backend/portal/views.py` (`AdminStaffView.post`, `HRInternViewSet.create`) | `test_phase1_auth_rbac_and_admin_governance_module`, `test_phase10_security_full_rbac_matrix_file_acl_uploads_sqli_xss_and_ratelimit` | Verified |
| **ADM-04** | Authorise a Mentor to view another Mentor's interns | `backend/portal/views.py` (`AdminGrantsView`, `get_authorized_owner_mentor_ids`), `frontend/src/pages/admin/AdminGrants.jsx` | `test_phase1_auth_rbac_and_admin_governance_module`, `test_phase3_mentor_projects_ownership_multi_assign_status_engine_and_due_date_validation` | Verified |
| **ADM-05** | Configure certificate template (layout, program title, signature, designation, accent) | `backend/portal/models.py` (`CertificateTemplate`), `backend/portal/views.py` (`AdminCertificateTemplateView`), `frontend/src/pages/admin/AdminTemplate.jsx` | `test_phase5_internship_completion_per_period_certificates_template_pdf_and_duplicate_prevention`, `test_phase9_branding_logo_emails_certificate_pdf_and_admin_sync` | Verified |
| **ADM-06** | Access all certificate requests and approved/rejected certificate records | `backend/portal/views.py` (`HRCertificatesViewSet`), `frontend/src/pages/hr/CertificatesList.jsx` | `test_phase5_internship_completion_per_period_certificates_template_pdf_and_duplicate_prevention` | Verified |
| **ADM-07** | **[NEW]** Manage Internship Structure table (add, edit, delete) | `backend/portal/views.py` (`InternshipStructureViewSet`), `frontend/src/pages/hr/HRInternshipStructure.jsx` | `test_phase8_dashboards_kpi_counts_mentor_scoping_and_structure_crud_permissions` | Verified |
| **ADM-08** | **[NEW]** Manage configurable Departments and Source options | `backend/portal/views.py` (`AdminDepartmentViewSet`, `AdminSourceOptionViewSet`), `frontend/src/pages/admin/AdminCatalogs.jsx` | `test_phase1_auth_rbac_and_admin_governance_module` | Verified |
| **ADM-09** | **[NEW]** View all HR/Mentor/Intern attendance and correct records with mandatory reason | `backend/portal/views.py` (`StaffAttendanceViewSet.correct`, `StaffAttendanceViewSet.report`), `frontend/src/pages/common/StaffAttendance.jsx` | `test_phase7_attendance_config_flags_overnight_multi_session_report_and_manual_correction` | Verified |
| **ADM-10** | **[NEW]** Update portal logo applied to header, login, favicon, emails & certificate PDFs | `assets/logo.png`, `backend/portal/services.py` (`resolve_portal_branding`), `backend/portal/views.py` (`AdminBranding*`), `frontend/src/pages/admin/AdminBranding.jsx`, `frontend/src/components/Logo.jsx` | `test_phase9_branding_logo_emails_certificate_pdf_and_admin_sync`, `test_website_branding_and_theme_lifecycle` | Verified |
| **ADM-11** | View and filter activity log (user, action, date & time) | `backend/portal/models.py` (`ActivityLog`), `backend/portal/views.py` (`record_activity_log`, `AdminActivityLogsView`), `frontend/src/pages/admin/AdminLogs.jsx` | `test_phase1_auth_rbac_and_admin_governance_module`, `test_phase10_e2e_workflows_a_to_d_including_beat_4x1m_four_certificates` | Verified |
| **ADM-12** | Admin Dashboard KPIs + Department/Source breakdown + today's attendance summary | `backend/portal/views.py` (`AdminDashboardView`, `_build_org_dashboard_breakdowns`), `frontend/src/pages/admin/AdminDashboard.jsx`, `frontend/src/components/DashboardCharts.jsx` | `test_phase8_dashboards_kpi_counts_mentor_scoping_and_structure_crud_permissions` | Verified |

---

## Module 2: HR MANAGER (`HR-01` .. `HR-30`)

| ID | Requirement Summary | Implementation Code | Automated Test(s) | Status |
|---|---|---|---|---|
| **HR-01** | Login with valid credentials & forced initial password change on first login | `backend/portal/views.py` (`PortalLoginView`, `ChangePasswordView`, `AdminStaffView`), `frontend/src/components/ProtectedRoute.jsx`, `frontend/src/pages/ChangePassword.jsx` | `test_phase1_auth_rbac_and_admin_governance_module`, `test_automatic_intern_account_creation_credentials_and_first_login_flow` | Verified |
| **HR-02** | Dashboard KPIs (total/active/unassigned interns, mentors, assigned/completed/pending/overdue projects, completed internships, pending certs) | `backend/portal/views.py` (`HRDashboardView`), `frontend/src/pages/hr/HRDashboard.jsx` | `test_phase8_dashboards_kpi_counts_mentor_scoping_and_structure_crud_permissions` | Verified |
| **HR-03** | Dedicated Certification section listing certificates awaiting HR approval | `backend/portal/views.py` (`HRDashboardView`), `frontend/src/pages/hr/HRDashboard.jsx`, `frontend/src/pages/hr/CertificatesList.jsx` | `test_phase8_dashboards_kpi_counts_mentor_scoping_and_structure_crud_permissions`, `test_phase5_*` | Verified |
| **HR-04** | Mentor-wise intern distribution & active vs completed internships | `backend/portal/views.py` (`_build_org_dashboard_breakdowns`, `HRDashboardView`), `frontend/src/pages/hr/HRDashboard.jsx` | `test_phase8_dashboards_kpi_counts_mentor_scoping_and_structure_crud_permissions` | Verified |
| **HR-05** | **[NEW]** Dashboard Punch In/Out widget and today's attendance status | `frontend/src/components/DashboardAttendanceCard.jsx`, `frontend/src/components/AttendanceHeaderWidget.jsx`, `frontend/src/pages/hr/HRDashboard.jsx` | `test_phase7_attendance_config_flags_overnight_multi_session_report_and_manual_correction` | Verified |
| **HR-06..09** | Intern registration (Name, Phone 1/2, Email unique, Address, Qualification, **Department** 6 options, **Source** Direct / Direct DatGUC / BEAT) | `backend/portal/serializers.py` (`InternCreateSerializer`), `backend/portal/views.py` (`HRInternViewSet`), `frontend/src/pages/hr/InternsList.jsx`, `frontend/src/pages/hr/HRImportInterns.jsx` | `test_phase2_hr_intern_registration_allocation_and_mentor_reassignment`, `test_hr_intern_management_and_csv_excel_bulk_import_suite` | Verified |
| **HR-10..13** | Auto-create intern account (email/username login), strong random initial password, welcome email, forced first-login password change | `backend/portal/serializers.py` (`InternCreateSerializer`), `backend/portal/views.py` (`PortalLoginView`, `ChangePasswordView`), `backend/portal/events.py` | `test_automatic_intern_account_creation_credentials_and_first_login_flow`, `test_phase2_hr_intern_registration_allocation_and_mentor_reassignment` | Verified |
| **HR-14..18** | **[NEW]** Data Analytics + BEAT → 4 months split into 4 consecutive 1-month separate internships (no overlap/gap); other combos use Internship Structure | `backend/portal/intern_import_service.py` (`calculate_calendar_month_periods`, `allocate_internship_periods_for_intern`), `backend/portal/models.py` (`InternshipPeriod`) | `test_phase2_hr_intern_registration_allocation_and_mentor_reassignment`, `test_attendance_structure_project_duration_and_beat_4_period_allocation`, `test_phase10_e2e_workflows_a_to_d_including_beat_4x1m_four_certificates` | Verified |
| **HR-19** | **[NEW]** Regenerate periods on Department/Source edit only if no period started; otherwise block with clear message | `backend/portal/intern_import_service.py` (`can_regenerate_periods_for_intern`), `backend/portal/serializers.py` (`UserSerializer.update`) | `test_phase2_hr_intern_registration_allocation_and_mentor_reassignment` | Verified |
| **HR-20** | Interns table shows Department & Source columns with filter, search, and sorting | `backend/portal/views.py` (`HRInternViewSet.get_queryset`), `frontend/src/pages/hr/InternsList.jsx` | `test_phase2_hr_intern_registration_allocation_and_mentor_reassignment` | Verified |
| **HR-21..23** | Assign & reassign mentors with no max limit; mentor intern count updates automatically | `backend/portal/views.py` (`HRInternViewSet.assign_mentor`), `backend/portal/models.py` (`MentorAssignment`) | `test_phase2_hr_intern_registration_allocation_and_mentor_reassignment` | Verified |
| **HR-24..28** | Review pending certificate requests, approve (PDF + unique ID + email) or reject (record + notify), access full certificate records | `backend/portal/views.py` (`HRCertificatesViewSet`), `backend/portal/services.py` (`generate_certificate_pdf`), `frontend/src/pages/hr/CertificatesList.jsx` | `test_phase5_internship_completion_per_period_certificates_template_pdf_and_duplicate_prevention`, `test_phase10_e2e_workflows_a_to_d_including_beat_4x1m_four_certificates` | Verified |
| **HR-29** | **[NEW]** HR views & edits Internship Structure table | `backend/portal/views.py` (`InternshipStructureViewSet`), `frontend/src/pages/hr/HRInternshipStructure.jsx` | `test_phase8_dashboards_kpi_counts_mentor_scoping_and_structure_crud_permissions` | Verified |
| **HR-30** | **[NEW]** HR Punch In/Out, own history, staff attendance reports with filters, summaries & CSV export | `backend/portal/views.py` (`StaffAttendanceViewSet`), `frontend/src/pages/common/StaffAttendance.jsx` | `test_phase7_attendance_config_flags_overnight_multi_session_report_and_manual_correction` | Verified |

---

## Module 3: MENTOR (TEAM LEAD) (`MEN-01` .. `MEN-34`)

| ID | Requirement Summary | Implementation Code | Automated Test(s) | Status |
|---|---|---|---|---|
| **MEN-01..02** | Login & Mentor Dashboard strictly scoped to own interns (assigned/active/completed internships, project counts, awaiting evaluation, pending corrections, resubmission reviews, upcoming presentations, intern-wise progress) | `backend/portal/views.py` (`MentorDashboardView`), `frontend/src/pages/mentor/MentorDashboard.jsx` | `test_phase8_dashboards_kpi_counts_mentor_scoping_and_structure_crud_permissions` | Verified |
| **MEN-03** | **[NEW]** Mentor Dashboard Punch In/Out widget | `frontend/src/components/DashboardAttendanceCard.jsx`, `frontend/src/pages/mentor/MentorDashboard.jsx` | `test_phase7_attendance_config_flags_overnight_multi_session_report_and_manual_correction` | Verified |
| **MEN-04..09** | Reusable projects (Title, multi-select Tools Used, Instructions, file/text Data Source, PDF-only Instruction Doc, **[NEW]** Duration number+unit); creator-only edit ownership | `backend/portal/models.py` (`Project`), `backend/portal/serializers.py` (`ProjectSerializer`), `backend/portal/views.py` (`MentorProjectsViewSet`), `frontend/src/pages/mentor/MentorProjects.jsx` | `test_phase3_mentor_projects_ownership_multi_assign_status_engine_and_due_date_validation` | Verified |
| **MEN-10..12** | Scoped "My Interns" list (+ Admin-authorised grants); full intern profile incl. Department, Source & 4 BEAT 1-month periods with statuses | `backend/portal/views.py` (`MentorInternsView`, `get_authorized_owner_mentor_ids`), `frontend/src/pages/mentor/MentorInterns.jsx` | `test_phase3_mentor_projects_ownership_multi_assign_status_engine_and_due_date_validation` | Verified |
| **MEN-13..17** | Assign project to intern (multi-assign, independent records, auto due date = assigned + duration validated against period, 8-state status engine + scheduled Overdue sweep) | `backend/portal/views.py` (`MentorAssignmentsViewSet`, `calculate_default_due_date`, `VALID_ASSIGNMENT_STATUS_TRANSITIONS`), `backend/portal/tasks.py`, `frontend/src/pages/mentor/MentorAssignments.jsx` | `test_phase3_mentor_projects_ownership_multi_assign_status_engine_and_due_date_validation` | Verified |
| **MEN-18..20** | Review/approve/reject extension requests with revised due date, update deadline & keep history | `backend/portal/views.py` (`MentorExtensionRequestsViewSet`), `frontend/src/pages/mentor/MentorExtensions.jsx` | `test_phase4_intern_mentor_delivery_workflow_append_only_submissions_extensions_presentations_and_notes` | Verified |
| **MEN-21..22** | Schedule, reschedule & cancel presentations with Google Meet link; auto-notify intern | `backend/portal/views.py` (`MentorPresentationsViewSet`), `frontend/src/pages/mentor/MentorPresentations.jsx` | `test_phase4_intern_mentor_delivery_workflow_append_only_submissions_extensions_presentations_and_notes` | Verified |
| **MEN-23..26** | Review files, score 0–100, mark completed or request corrections with feedback; full revision history reflected in intern profile | `backend/portal/views.py` (`MentorAssignmentsViewSet.evaluate`), `backend/portal/models.py` (`Evaluation`, `Submission`), `frontend/src/pages/mentor/MentorAssignments.jsx` | `test_phase4_intern_mentor_delivery_workflow_append_only_submissions_extensions_presentations_and_notes` | Verified |
| **MEN-27..28** | Dated individual Mentor notes with author, date, time & full history | `backend/portal/models.py` (`MentorNote`), `backend/portal/views.py` (`MentorInternNotesView`), `frontend/src/pages/mentor/MentorInterns.jsx` | `test_phase4_intern_mentor_delivery_workflow_append_only_submissions_extensions_presentations_and_notes` | Verified |
| **MEN-29..33** | Independent mentor-only internship completion (separate per 1-month BEAT period), record start/end/completion/approver, idempotent auto CertificateRequest | `backend/portal/views.py` (`complete_internship_or_period_for_mentor`), `backend/portal/models.py` (`Certificate`, `CertificateRequest`, `InternshipPeriod`), `frontend/src/pages/mentor/MentorInterns.jsx` | `test_phase5_internship_completion_per_period_certificates_template_pdf_and_duplicate_prevention`, `test_phase10_e2e_workflows_a_to_d_including_beat_4x1m_four_certificates` | Verified |
| **MEN-34** | **[NEW]** Mentor Punch In/Out and own attendance history | `backend/portal/views.py` (`StaffAttendanceViewSet`), `frontend/src/pages/common/StaffAttendance.jsx` | `test_phase7_attendance_config_flags_overnight_multi_session_report_and_manual_correction` | Verified |

---

## Module 4: INTERN (`INT-01` .. `INT-21`)

| ID | Requirement Summary | Implementation Code | Automated Test(s) | Status |
|---|---|---|---|---|
| **INT-01..02** | Login with email/username, forced first-login password change; strict isolation to own data | `backend/portal/views.py` (`PortalLoginView`, `ChangePasswordView`, `IsIntern`), `frontend/src/components/ProtectedRoute.jsx` | `test_automatic_intern_account_creation_credentials_and_first_login_flow`, `test_phase4_*`, `test_phase10_security_*` | Verified |
| **INT-03..04** | View profile (personal, qualification, mentor, start date, projects, scores, presentations, mentor remarks, **[NEW]** Department, Source & 1-month periods with statuses) | `backend/portal/views.py` (`InternProfileView`), `frontend/src/pages/intern/InternDashboard.jsx` | `test_phase4_*`, `test_phase8_*` | Verified |
| **INT-05..07** | View assigned projects, instructions, dates, status, evaluation, **[NEW]** project duration, and download datasets & PDF instructions privately | `backend/portal/views.py` (`InternAssignmentsViewSet`, `PrivateProjectFileDownloadView`), `frontend/src/pages/intern/InternProjects.jsx` | `test_phase4_*`, `test_phase10_security_full_rbac_matrix_file_acl_uploads_sqli_xss_and_ratelimit` | Verified |
| **INT-08..09** | Request deadline extension with reason & requested date; view Pending/Approved/Rejected status | `backend/portal/views.py` (`InternExtensionViewSet`), `frontend/src/pages/intern/InternProjects.jsx` | `test_phase4_intern_mentor_delivery_workflow_append_only_submissions_extensions_presentations_and_notes` | Verified |
| **INT-10..12** | Timestamped project uploads, revised submissions on correction request, append-only history (never overwrites) | `backend/portal/models.py` (`Submission`), `backend/portal/views.py` (`InternAssignmentsViewSet.submit`), `frontend/src/pages/intern/InternProjects.jsx` | `test_phase4_*`, `test_phase10_e2e_workflows_a_to_d_including_beat_4x1m_four_certificates` | Verified |
| **INT-13..14** | View presentation schedules (auto-updated) and 0–100 scores, mentor feedback, correction requests & project completion status | `backend/portal/views.py` (`InternPresentationsViewSet`, `InternAssignmentsViewSet`), `frontend/src/pages/intern/InternPresentations.jsx`, `frontend/src/pages/intern/InternProjects.jsx` | `test_phase4_*` | Verified |
| **INT-15..17** | View overall internship status (distinct from project completion) + start/end/completion dates, certificate approval status, download PDF & receive certificate email | `backend/portal/views.py` (`InternProfileView`, `InternCertificateView`, `HRCertificatesViewSet.download_pdf`), `frontend/src/pages/intern/InternDashboard.jsx`, `frontend/src/pages/intern/InternCertificate.jsx` | `test_phase5_*`, `test_phase8_*`, `test_phase10_e2e_*` | Verified |
| **INT-18..20** | Notification centre (read/unread, history), unified event emails for all triggers, and daily 09:00 AM `Asia/Kolkata` deadline reminder 1 day before current approved due date | `backend/portal/events.py`, `backend/portal/services.py`, `backend/portal/tasks.py` (`send_daily_deadline_reminders`), `frontend/src/pages/common/NotificationCenter.jsx` | `test_phase6_notifications_domain_events_deadline_reminders_dedup_and_email_retry` | Verified |
| **INT-21** | **[NEW]** Intern Punch In/Out widget and own attendance history (controlled via `ATTENDANCE_ENABLED_ROLES` config flag) | `backend/internship_backend/settings.py`, `backend/portal/views.py` (`StaffAttendanceViewSet`), `frontend/src/components/DashboardAttendanceCard.jsx`, `frontend/src/pages/intern/InternDashboard.jsx`, `frontend/src/pages/common/StaffAttendance.jsx` | `test_phase7_attendance_config_flags_overnight_multi_session_report_and_manual_correction` | Verified |

---

## Cross-Module Rules & Hardening (`INV-01..10`, `SEC-01..06`)

| Area | Verification Artifacts | Status |
|---|---|---|
| **UI [NEW] (Beat `#4C3D9F` Logo Brand + WCAG AA)** | Official logo installed at `assets/logo.png` & `frontend/public/beat-logo.png`, Beat `#4C3D9F` theme across all pages/dashboards/buttons/emails/PDFs, `16px` min body text, `>= 4.5:1` contrast, zebra tables, visible focus, Lighthouse A11y **100** / SEO **100** | Verified |
| **Security (`SEC-01..04`)** | PBKDF2 hashed passwords, full RBAC matrix test across all 22 endpoint groups, private file ACLs (`401`/`403` unauthorised, `200` + `nosniff` authorised), `%PDF` magic-byte & 25 MB upload validation, login rate limiting (`429`), parameterized ORM & HTML-escaped email templates | Verified |
| **Logging (`INV-07`)** | `ActivityLog` written for user/staff lifecycle, grants, imports, assignments, submissions, evaluations, extensions, presentations, notes, completion, certificates, templates, branding & attendance corrections | Verified |
| **Notifications (`INV-08`)** | Single `dispatch_domain_event` (`event_id`) creates de-duplicated portal `Notification` + `EmailLog` with retry support | Verified |
| **Production Readiness (`SEC-05..06`)** | Composite DB indexes (`0014`), pagination, N+1 query verification, `Dockerfile` (backend & frontend), `docker-compose.yml`, `settings_production.py`, OpenAPI 3.0.3 (`/api/schema/`, `/api/docs/`), `docs/USER_GUIDE.md`, `docs/DEPLOYMENT_AND_BACKUP.md` | Verified |

---

<!-- AUTO-GENERATED PYTEST REQUIREMENT COVERAGE START -->

## Automated Pytest Requirement Coverage Report (`@pytest.mark.req`)

Auto-generated from `backend/portal/tests_suite/` — **111 distinct requirement & QA IDs** tagged directly in pytest.

| Requirement / QA ID | Linked Pytest Test(s) |
|---|---|
| **ADM-01** | `test_rbac_and_object_perms.py::test_rbac_matrix_all_endpoints_x_all_roles` |
| **ADM-02** | `test_rbac_and_object_perms.py::test_admin_staff_crud_and_cannot_create_intern` |
| **ADM-03** | `test_rbac_and_object_perms.py::test_admin_staff_crud_and_cannot_create_intern` |
| **ADM-04** | `test_rbac_and_object_perms.py::test_object_level_permissions_intern_and_mentor_and_grants` |
| **ADM-05** | `test_time_email_pdf_security_perf.py::test_certificate_pdf_contents_with_pdfplumber` |
| **ADM-10** | `test_time_email_pdf_security_perf.py::test_certificate_pdf_contents_with_pdfplumber` |
| **ADM-T03** | `test_rbac_and_object_perms.py::test_admin_staff_crud_and_cannot_create_intern` |
| **ADM-T04** | `test_rbac_and_object_perms.py::test_admin_staff_crud_and_cannot_create_intern` |
| **ADM-T05** | `test_rbac_and_object_perms.py::test_admin_staff_crud_and_cannot_create_intern` |
| **ADM-T06** | `test_rbac_and_object_perms.py::test_admin_staff_crud_and_cannot_create_intern` |
| **ADM-T09** | `test_rbac_and_object_perms.py::test_object_level_permissions_intern_and_mentor_and_grants` |
| **C-01** | `test_rbac_and_object_perms.py::test_auth_login_rate_limit_deactivated_and_weak_password` |
| **C-02** | `test_rbac_and_object_perms.py::test_auth_login_rate_limit_deactivated_and_weak_password` |
| **C-03** | `test_rbac_and_object_perms.py::test_auth_login_rate_limit_deactivated_and_weak_password` |
| **C-04** | `test_rbac_and_object_perms.py::test_auth_login_rate_limit_deactivated_and_weak_password` |
| **C-05** | `test_rbac_and_object_perms.py::test_auth_login_rate_limit_deactivated_and_weak_password` |
| **C-07** | `test_rbac_and_object_perms.py::test_rbac_matrix_all_endpoints_x_all_roles` |
| **C-08** | `test_rbac_and_object_perms.py::test_rbac_matrix_all_endpoints_x_all_roles` |
| **C-09** | `test_rbac_and_object_perms.py::test_auth_login_rate_limit_deactivated_and_weak_password` |
| **C-13** | `test_time_email_pdf_security_perf.py::test_domain_event_single_email_and_portal_notification_dedup` |
| **C-14** | `test_time_email_pdf_security_perf.py::test_freezegun_attendance_overnight_double_punch_and_autoclose` |
| **C-15** | `test_time_email_pdf_security_perf.py::test_freezegun_attendance_overnight_double_punch_and_autoclose` |
| **C-16** | `test_time_email_pdf_security_perf.py::test_freezegun_attendance_overnight_double_punch_and_autoclose` |
| **C-17** | `test_time_email_pdf_security_perf.py::test_freezegun_attendance_overnight_double_punch_and_autoclose` |
| **C-18** | `test_time_email_pdf_security_perf.py::test_freezegun_attendance_overnight_double_punch_and_autoclose` |
| **C-20** | `test_time_email_pdf_security_perf.py::test_freezegun_attendance_overnight_double_punch_and_autoclose` |
| **HR-01** | `test_rbac_and_object_perms.py::test_auth_login_rate_limit_deactivated_and_weak_password` |
| **HR-14** | `test_allocation_service.py::test_allocation_department_x_source_matrix` |
| **HR-15** | `test_allocation_service.py::test_allocation_department_x_source_matrix` |
| **HR-16** | `test_allocation_service.py::test_allocation_department_x_source_matrix` |
| **HR-17** | `test_allocation_service.py::test_allocation_department_x_source_matrix`, `test_allocation_service.py::test_month_end_and_leap_year_period_boundaries` |
| **HR-18** | `test_allocation_service.py::test_allocation_department_x_source_matrix` |
| **HR-19** | `test_allocation_service.py::test_edit_department_source_before_vs_after_start` |
| **HR-24** | `test_status_machines_and_workflows.py::test_beat_four_per_period_certificates_and_duplicate_prevention` |
| **HR-25** | `test_status_machines_and_workflows.py::test_beat_four_per_period_certificates_and_duplicate_prevention` |
| **HR-26** | `test_status_machines_and_workflows.py::test_beat_four_per_period_certificates_and_duplicate_prevention`, `test_time_email_pdf_security_perf.py::test_certificate_pdf_contents_with_pdfplumber` |
| **HR-27** | `test_status_machines_and_workflows.py::test_beat_four_per_period_certificates_and_duplicate_prevention` |
| **HR-30** | `test_time_email_pdf_security_perf.py::test_freezegun_attendance_overnight_double_punch_and_autoclose` |
| **HR-T17** | `test_allocation_service.py::test_allocation_department_x_source_matrix` |
| **HR-T18** | `test_allocation_service.py::test_allocation_department_x_source_matrix` |
| **HR-T20** | `test_allocation_service.py::test_allocation_department_x_source_matrix` |
| **HR-T21** | `test_allocation_service.py::test_allocation_department_x_source_matrix` |
| **HR-T22** | `test_allocation_service.py::test_allocation_department_x_source_matrix` |
| **HR-T23** | `test_allocation_service.py::test_month_end_and_leap_year_period_boundaries` |
| **HR-T24** | `test_allocation_service.py::test_edit_department_source_before_vs_after_start` |
| **HR-T25** | `test_allocation_service.py::test_edit_department_source_before_vs_after_start` |
| **HR-T35** | `test_time_email_pdf_security_perf.py::test_certificate_pdf_contents_with_pdfplumber` |
| **HR-T37** | `test_status_machines_and_workflows.py::test_beat_four_per_period_certificates_and_duplicate_prevention` |
| **HR-T39** | `test_status_machines_and_workflows.py::test_beat_four_per_period_certificates_and_duplicate_prevention` |
| **INT-01** | `test_rbac_and_object_perms.py::test_auth_login_rate_limit_deactivated_and_weak_password` |
| **INT-02** | `test_rbac_and_object_perms.py::test_object_level_permissions_intern_and_mentor_and_grants` |
| **INT-08** | `test_status_machines_and_workflows.py::test_extension_request_validation_approve_and_reject` |
| **INT-09** | `test_status_machines_and_workflows.py::test_extension_request_validation_approve_and_reject` |
| **INT-10** | `test_status_machines_and_workflows.py::test_append_only_submissions_score_bounds_and_no_auto_internship_complete` |
| **INT-11** | `test_status_machines_and_workflows.py::test_append_only_submissions_score_bounds_and_no_auto_internship_complete` |
| **INT-12** | `test_status_machines_and_workflows.py::test_append_only_submissions_score_bounds_and_no_auto_internship_complete` |
| **INT-16** | `test_time_email_pdf_security_perf.py::test_certificate_pdf_contents_with_pdfplumber` |
| **INT-18** | `test_time_email_pdf_security_perf.py::test_domain_event_single_email_and_portal_notification_dedup` |
| **INT-19** | `test_time_email_pdf_security_perf.py::test_domain_event_single_email_and_portal_notification_dedup` |
| **INT-20** | `test_time_email_pdf_security_perf.py::test_freezegun_deadline_reminder_uses_extended_date_and_skips_completed` |
| **INT-21** | `test_time_email_pdf_security_perf.py::test_freezegun_attendance_overnight_double_punch_and_autoclose` |
| **INT-T02** | `test_rbac_and_object_perms.py::test_object_level_permissions_intern_and_mentor_and_grants` |
| **INT-T08** | `test_time_email_pdf_security_perf.py::test_private_file_security_and_upload_validation` |
| **INT-T09** | `test_status_machines_and_workflows.py::test_extension_request_validation_approve_and_reject` |
| **INT-T10** | `test_status_machines_and_workflows.py::test_extension_request_validation_approve_and_reject` |
| **INT-T12** | `test_status_machines_and_workflows.py::test_append_only_submissions_score_bounds_and_no_auto_internship_complete` |
| **INT-T13** | `test_time_email_pdf_security_perf.py::test_private_file_security_and_upload_validation` |
| **INT-T15** | `test_status_machines_and_workflows.py::test_append_only_submissions_score_bounds_and_no_auto_internship_complete` |
| **INT-T16** | `test_status_machines_and_workflows.py::test_append_only_submissions_score_bounds_and_no_auto_internship_complete` |
| **INT-T17** | `test_status_machines_and_workflows.py::test_append_only_submissions_score_bounds_and_no_auto_internship_complete` |
| **INT-T24** | `test_time_email_pdf_security_perf.py::test_certificate_pdf_contents_with_pdfplumber` |
| **INT-T27** | `test_time_email_pdf_security_perf.py::test_freezegun_deadline_reminder_uses_extended_date_and_skips_completed` |
| **INT-T28** | `test_time_email_pdf_security_perf.py::test_freezegun_deadline_reminder_uses_extended_date_and_skips_completed` |
| **INT-T29** | `test_time_email_pdf_security_perf.py::test_freezegun_deadline_reminder_uses_extended_date_and_skips_completed` |
| **INV-08** | `test_time_email_pdf_security_perf.py::test_domain_event_single_email_and_portal_notification_dedup` |
| **INV-09** | `test_rbac_and_object_perms.py::test_rbac_matrix_all_endpoints_x_all_roles` |
| **INV-10** | `test_time_email_pdf_security_perf.py::test_private_file_security_and_upload_validation` |
| **MEN-07** | `test_time_email_pdf_security_perf.py::test_private_file_security_and_upload_validation` |
| **MEN-09** | `test_rbac_and_object_perms.py::test_object_level_permissions_intern_and_mentor_and_grants` |
| **MEN-10** | `test_rbac_and_object_perms.py::test_object_level_permissions_intern_and_mentor_and_grants` |
| **MEN-17** | `test_status_machines_and_workflows.py::test_assignment_status_machine_valid_and_invalid_transitions` |
| **MEN-18** | `test_status_machines_and_workflows.py::test_extension_request_validation_approve_and_reject` |
| **MEN-19** | `test_status_machines_and_workflows.py::test_extension_request_validation_approve_and_reject` |
| **MEN-20** | `test_status_machines_and_workflows.py::test_extension_request_validation_approve_and_reject` |
| **MEN-23** | `test_status_machines_and_workflows.py::test_append_only_submissions_score_bounds_and_no_auto_internship_complete` |
| **MEN-24** | `test_status_machines_and_workflows.py::test_append_only_submissions_score_bounds_and_no_auto_internship_complete` |
| **MEN-29** | `test_status_machines_and_workflows.py::test_append_only_submissions_score_bounds_and_no_auto_internship_complete` |
| **MEN-30** | `test_status_machines_and_workflows.py::test_beat_four_per_period_certificates_and_duplicate_prevention` |
| **MEN-32** | `test_status_machines_and_workflows.py::test_beat_four_per_period_certificates_and_duplicate_prevention` |
| **MEN-33** | `test_status_machines_and_workflows.py::test_beat_four_per_period_certificates_and_duplicate_prevention` |
| **MEN-34** | `test_time_email_pdf_security_perf.py::test_freezegun_attendance_overnight_double_punch_and_autoclose` |
| **MEN-T08** | `test_time_email_pdf_security_perf.py::test_private_file_security_and_upload_validation` |
| **MEN-T09** | `test_time_email_pdf_security_perf.py::test_private_file_security_and_upload_validation` |
| **MEN-T13** | `test_rbac_and_object_perms.py::test_object_level_permissions_intern_and_mentor_and_grants` |
| **MEN-T16** | `test_rbac_and_object_perms.py::test_object_level_permissions_intern_and_mentor_and_grants` |
| **MEN-T29** | `test_status_machines_and_workflows.py::test_assignment_status_machine_valid_and_invalid_transitions` |
| **MEN-T30** | `test_time_email_pdf_security_perf.py::test_freezegun_deadline_reminder_uses_extended_date_and_skips_completed` |
| **MEN-T32** | `test_status_machines_and_workflows.py::test_extension_request_validation_approve_and_reject` |
| **MEN-T33** | `test_status_machines_and_workflows.py::test_extension_request_validation_approve_and_reject` |
| **MEN-T44** | `test_status_machines_and_workflows.py::test_append_only_submissions_score_bounds_and_no_auto_internship_complete` |
| **MEN-T45** | `test_status_machines_and_workflows.py::test_append_only_submissions_score_bounds_and_no_auto_internship_complete` |
| **MEN-T46** | `test_status_machines_and_workflows.py::test_append_only_submissions_score_bounds_and_no_auto_internship_complete` |
| **MEN-T48** | `test_status_machines_and_workflows.py::test_append_only_submissions_score_bounds_and_no_auto_internship_complete` |
| **MEN-T54** | `test_status_machines_and_workflows.py::test_beat_four_per_period_certificates_and_duplicate_prevention` |
| **MEN-T55** | `test_status_machines_and_workflows.py::test_beat_four_per_period_certificates_and_duplicate_prevention` |
| **MEN-T56** | `test_status_machines_and_workflows.py::test_beat_four_per_period_certificates_and_duplicate_prevention` |
| **NF-05** | `test_time_email_pdf_security_perf.py::test_query_count_bounds_on_dashboards_and_lists` |
| **SEC-01** | `test_rbac_and_object_perms.py::test_rbac_matrix_all_endpoints_x_all_roles` |
| **SEC-02** | `test_time_email_pdf_security_perf.py::test_private_file_security_and_upload_validation` |
| **SEC-03** | `test_time_email_pdf_security_perf.py::test_private_file_security_and_upload_validation` |
| **SEC-05** | `test_time_email_pdf_security_perf.py::test_query_count_bounds_on_dashboards_and_lists` |

<!-- AUTO-GENERATED PYTEST REQUIREMENT COVERAGE END -->
