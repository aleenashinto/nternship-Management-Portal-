# Phase 0 – Data Model & Entity-Relationship Diagram (ERD)

This document defines the canonical database schema and Entity-Relationship Diagram (ERD) for the **Internship Management Portal** (`backend/portal/models.py`), enforcing all 10 immutable architectural rules.

---

## 1. Mermaid Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    User ||--o| InternProfile : "has (1:1)"
    Department ||--o{ InternProfile : "classifies"
    SourceOption ||--o{ InternProfile : "originates_from"
    Department ||--o{ InternshipStructure : "defines_structure"
    SourceOption ||--o{ InternshipStructure : "scopes_structure"
    User ||--o{ Internship : "intern_lifecycle"
    InternshipStructure ||--o{ Internship : "governs"
    Internship ||--o{ InternshipPeriod : "divided_into (1..4)"
    User ||--o{ MentorAssignment : "mentor_assigned_to_intern"
    User ||--o{ Project : "created_by_mentor"
    Project ||--o{ ProjectAssignment : "instantiated_as"
    User ||--o{ ProjectAssignment : "assigned_to_intern"
    ProjectAssignment ||--o{ Submission : "append_only_versions"
    ProjectAssignment ||--o{ Evaluation : "evaluated_by_mentor"
    Submission ||--o{ Evaluation : "evaluates_version"
    ProjectAssignment ||--o{ ExtensionRequest : "requests_due_date_change"
    ProjectAssignment ||--o{ Presentation : "presented_in"
    User ||--o{ MentorNote : "dated_mentor_notes"
    Internship ||--o| CertificateRequest : "auto_created_on_completion"
    CertificateRequest ||--o| Certificate : "issued_after_hr_approval"
    CertificateTemplate ||--o{ Certificate : "formats_pdf"
    User ||--o{ Notification : "receives_in_portal"
    User ||--o{ EmailLog : "receives_email"
    User ||--o{ ActivityLog : "writes_audit_trail"
    User ||--o{ AttendanceRecord : "punches_in_out"
    User ||--o{ SiteSetting : "updates_logo_branding"
```

---

## 2. Canonical Entities & Schema Specification

| # | Entity Name | Django Model / DB Table | Key Fields & Constraints | Immutable Rule Enforced |
|---|---|---|---|---|
| 1 | **`User(role)`** | `User` (`portal_user`) | `id`, `username` (UNIQUE), `email`, `password` (hashed), `role` (`ADMIN`, `HR`, `MENTOR`, `INTERN`), `must_change_password`, `is_active` | Rules 9, 10 |
| 2 | **`InternProfile`** | `InternProfile` (`intern_profiles`) | `id`, `user` (OneToOne -> `User`), `intern_code` (UNIQUE), `department_ref` (FK -> `Department`), `source_option` (FK -> `SourceOption`), `phone`, `phone2`, `address`, `college`, `education_qualification`, `course_name`, `course_code`, `batch`, `assigned_mentor` (FK -> `User`), `hr_contact` (FK -> `User`) | Rules 4, 9 |
| 3 | **`Department`** | `Department` / `InternDepartment` (`portal_interndepartment`) | `id`, `name` (UNIQUE: `HR Analytics`, `Data Analytics`, `Data Science`, `Financial Analytics`, `Healthcare Analytics`, `Other`), `code`, `description`, `head_mentor`, `is_active` | Seeded 6 canonical rows |
| 4 | **`SourceOption`** | `SourceOption` (`source_options`) | `id`, `name` (UNIQUE: `Direct DatGUC`, `BEAT`), `code` (`DIRECT_DATGUC`, `BEAT`), `description`, `is_active` | Seeded canonical source options |
| 5 | **`InternshipStructure`** | `InternshipStructure` (`internship_structure`) | `id`, `department`, `source`, `total_duration_months`, `total_duration`, `number_of_projects`, `is_active`; `UNIQUE(department, source)` | Rules 4, 7 |
| 6 | **`Internship`** | `Internship` (`internships`) | `id`, `intern` (OneToOne -> `User`), `structure` (FK -> `InternshipStructure`), `mentor` (FK -> `User`), `department`, `source`, `start_date`, `end_date`, `duration_months`, `status` (`NOT_STARTED`, `ACTIVE`, `COMPLETED`, `CERTIFICATE_PENDING`, `CERTIFICATE_APPROVED`, `CERTIFICATE_REJECTED`), `completed_at`, `completed_by` (FK -> `User`), `completion_remarks` | **Rules 3 & 4**: Dates live on `Internship`; only Mentor completes it |
| 7 | **`InternshipPeriod`** | `InternshipPeriod` (`internship_periods`) | `id`, `internship` (FK -> `Internship`, nullable), `intern` (FK -> `User`), `structure` (FK -> `InternshipStructure`), `period_number` (`1..4`), `period_title`, `start_date`, `end_date`, `duration` (`1 Month`), `assigned_project` (FK -> `Project`), `assigned_mentor` (FK -> `User`), `status`, `completion_date`, `progress_percentage`, `evaluation_score`; `UNIQUE(intern, period_number)` | Rule 4 & 4×1M BEAT Data Analytics rule |
| 8 | **`MentorAssignment`** | `MentorAssignment` (`mentor_assignments`) | `id`, `intern` (FK -> `User`), `mentor` (FK -> `User`), `assigned_by` (FK -> `User`), `is_primary`, `is_cross_mentor_grant`, `owner_mentor` (FK -> `User`, nullable), `active`, `assigned_at`, `revoked_at` | Tracks mentor-to-intern allocation & cross-mentor grants (Rule 7, 9) |
| 9 | **`Project(duration_value, duration_unit)`** | `Project` (`portal_project`) | `id`, `title`, `department`, `duration_value` (`PositiveIntegerField`, default `1`), `duration_unit` (`MONTHS` / `WEEKS` / `DAYS`, default `MONTHS`), `project_duration`, `duration_months`, `tools_used` (JSON), `instructions`, `instruction_pdf`, `data_source_type`, `data_source_description`, `data_source_file`, `created_by` (FK -> `User`) | **Rule 1 & 4**: Reusable template; no intern start/end dates or scores |
| 10 | **`ProjectAssignment`** | `ProjectAssignment` (`portal_projectassignment`) | `id`, `project` (FK -> `Project`), `intern` (FK -> `User`), `mentor` (FK -> `User`), `assigned_date`, `due_date`, `status` (8 states), `score`, `evaluation_notes`, `submitted_at`, `evaluated_at` | **Rule 1**: Separate from `Project`; owns its own dates, status, scores |
| 11 | **`Submission`** | `Submission` (`project_submissions`) | `id`, `assignment` (FK -> `ProjectAssignment`), `submitted_by` (FK -> `User`), `version` (`1, 2, ...`), `submission_file`, `submission_notes`, `submitted_at`; `UNIQUE(assignment, version)` | **Rule 2**: Strictly append-only; auto-increments `version` |
| 12 | **`Evaluation`** | `Evaluation` (`project_evaluations`) | `id`, `assignment` (FK -> `ProjectAssignment`), `submission` (FK -> `Submission`, nullable), `evaluated_by` (FK -> `User`), `score` (`0..100`), `feedback`, `decision` (`COMPLETED` / `REVISION_REQUIRED`), `evaluated_at` | **Rule 1 & 2**: Immutable evaluation log |
| 13 | **`ExtensionRequest`** | `ExtensionRequest` (`portal_extensionrequest`) | `id`, `assignment` (FK -> `ProjectAssignment`), `intern` (FK -> `User`), `reason`, `requested_date`, `status` (`PENDING`, `APPROVED`, `REJECTED`), `mentor_notes`, `reviewed_by` (FK -> `User`), `created_at`, `reviewed_at` | Approving updates `ProjectAssignment.due_date` |
| 14 | **`Presentation`** | `Presentation` / `PresentationSchedule` (`portal_presentationschedule`) | `id`, `project` (FK -> `Project`), `assignment` (FK -> `ProjectAssignment`), `intern` (FK -> `User`), `mentor` (FK -> `User`), `presentation_date`, `presentation_time`, `google_meet_link`, `status` (`SCHEDULED`, `RESCHEDULED`, `COMPLETED`, `CANCELLED`), `notes` | Module 8 presentation scheduling |
| 15 | **`MentorNote`** | `MentorNote` (`mentor_notes`) | `id`, `intern` (FK -> `User`), `mentor` (FK -> `User`), `internship` (FK -> `Internship`, nullable), `assignment` (FK -> `ProjectAssignment`, nullable), `note_date`, `content`, `created_at` | **Rule 6**: Individual dated records; append-only |
| 16 | **`CertificateRequest`** | `CertificateRequest` (`certificate_requests`) | `id`, `internship` (OneToOne -> `Internship`), `intern` (FK -> `User`), `requested_by_mentor` (FK -> `User`), `status` (`PENDING`, `APPROVED`, `REJECTED`), `rejection_reason`, `reviewed_by_hr` (FK -> `User`), `requested_at`, `reviewed_at` | **Rule 5**: Auto-created only on Mentor internship completion; unique per internship |
| 17 | **`Certificate`** | `Certificate` (`portal_certificate`) | `id`, `certificate_request` (OneToOne -> `CertificateRequest`, nullable), `intern` (FK -> `User`), `status`, `certificate_number` (UNIQUE), `certificate_file`, `approved_by` (FK -> `User`), `request_date`, `approval_date` | **Rule 5**: PDF & certificate number generated only after HR approval |
| 18 | **`CertificateTemplate`** | `CertificateTemplate` (`certificate_templates`) | `id`, `organisation`, `program_title`, `body_text`, `signatory_name`, `signatory_title`, `accent_color`, `updated_by` (FK -> `User`), `updated_at` | Admin-configurable PDF template |
| 19 | **`Notification`** | `Notification` (`portal_notification`) | `id`, `event_id` (`db_index=True`), `recipient` (FK -> `User`), `title`, `message`, `notification_type`, `link`, `is_read`, `created_at` | **Rule 8**: De-duplicated with `EmailLog` via `event_id` |
| 20 | **`EmailLog`** | `EmailLog` (`email_logs`) | `id`, `event_id` (`db_index=True`), `recipient_user` (FK -> `User`, nullable), `recipient_email`, `subject`, `body`, `status` (`SENT`, `FAILED`, `LOGGED`), `sent_at`; `UNIQUE(event_id, recipient_email)` | **Rule 8**: De-duplicated email delivery log |
| 21 | **`ActivityLog`** | `ActivityLog` (`activity_logs`) | `id`, `actor` (FK -> `User`, nullable), `actor_username`, `actor_role`, `action`, `entity_type`, `entity_id`, `metadata` (JSON), `ip_address`, `created_at` | **Rule 7**: Audit trail for every state-changing action |
| 22 | **`AttendanceRecord`** | `AttendanceRecord` / `StaffAttendance` (`staff_attendance`) | `id`, `user` (FK -> `User`), `employee_name`, `employee_code`, `role`, `date`, `punch_in_time`, `punch_out_time`, `total_working_hours`, `working_hours_display`, `status`, `notes` | Daily staff & intern punch-in/punch-out tracking |
| 23 | **`SiteSetting(logo)`** | `SiteSetting` & `WebsiteBranding` (`site_settings` / `portal_websitebranding`) | `id`, `key` (UNIQUE, e.g. `site_logo`), `site_name`, `logo_url`, `primary_logo`, `dark_logo`, `light_logo`, `mobile_logo`, `favicon`, `value` (JSON), `updated_by` (FK -> `User`), `updated_at` | Single swappable Logo source across the portal |
