# Requirements Specification (Module Requirements Matrix)

Source of truth for the **Internship Management Portal**. Every requirement ID (`ADM-xx`, `HR-xx`, `MEN-xx`, `INT-xx`, `SYS-xx`) maps directly to backend/frontend implementation and automated tests in `/docs/TRACEABILITY.md`.

---

## 1. Immutable Architectural Invariants

1. **Rule 1 (`INV-01`)**: `Project` and `ProjectAssignment` are separate entities; each assignment has its own dates (`assigned_date`, `due_date`), `status`, `submissions`, and `scores`.
2. **Rule 2 (`INV-02`)**: `Submission` records are append-only (`version = 1, 2, ...`); resubmissions never overwrite prior submissions.
3. **Rule 3 (`INV-03`)**: `Internship` completion is independent of project completion; only an assigned `Mentor` (or `Admin`) completes an overall internship.
4. **Rule 4 (`INV-04`)**: Internship `start_date` and `end_date` live on the `Internship` (and `InternshipPeriod`), never on `Project`.
5. **Rule 5 (`INV-05`)**: `CertificateRequest` is auto-created (`PENDING`) only after Mentor internship completion (enforced unique per internship); `Certificate` PDF + email are generated only after HR approval; no duplicate requests or certificates.
6. **Rule 6 (`INV-06`)**: `MentorNote` rows are individual dated records (`created_at`, `note_date`) and never overwrite previous notes.
7. **Rule 7 (`INV-07`)**: Every important mutating action writes an `ActivityLog` (`user`, `role`, `action`, `entity_type`, `entity_id`, `metadata`, `timestamp`).
8. **Rule 8 (`INV-08`)**: In-portal `Notification` and `EmailLog` deliveries originate from the same domain event (`event_id`) and are de-duplicated per `(event_id, recipient)`.
9. **Rule 9 (`INV-09`)**: Role-Based Access Control (RBAC) is enforced server-side on every endpoint. `ADMIN` has full access.
10. **Rule 10 (`INV-10`)**: Passwords hashed (PBKDF2/Argon2/bcrypt); file uploads validated for extension, size, and content safety; private files served only via authorized endpoints.

---

## 2. Module Requirements List

### System & Foundation (`SYS-xx`)
- **SYS-01**: Scaffold `backend/`, `frontend/`, and `docs/` with environment configuration, linting, formatting, and test runners.
- **SYS-02**: Complete normalized data model & ERD in `/docs/DATA_MODEL.md` covering `User(role)`, `InternProfile`, `Department`, `SourceOption`, `InternshipStructure`, `Internship`, `InternshipPeriod`, `MentorAssignment`, `Project(duration_value, duration_unit)`, `ProjectAssignment`, `Submission`, `Evaluation`, `ExtensionRequest`, `Presentation`, `MentorNote`, `CertificateRequest`, `Certificate`, `CertificateTemplate`, `Notification`, `EmailLog`, `ActivityLog`, `AttendanceRecord`, `SiteSetting(logo)`.
- **SYS-03**: App shell with role-aware layout, routing, Axios API client, centralized error handling, and role-based route guards (`ProtectedRoute`).
- **SYS-04**: WCAG AA design system with `16px` minimum body text, high-contrast slate typography, reusable `DataTable`, `FormField`, `StatusBadge`, and a single swappable `Logo` component.
- **SYS-05**: Idempotent seed script (`python manage.py seed_data`) creating one user per role (`ADMIN`, `HR`, `MENTOR`, `INTERN`), six canonical departments, canonical source options (`Direct DatGUC`, `BEAT`), and `InternshipStructure` rows.

### Admin Module (`ADM-xx`)
- **ADM-01**: Admin dashboard with system-wide KPIs (`total_hr`, `total_mentors`, `total_interns`, `active_internships`, `completed_internships`, `pending_certificates`).
- **ADM-02**: Create, view, edit, activate, and deactivate HR and Mentor user accounts.
- **ADM-03**: Manage Cross-Mentor Access Grants (`MentorAssignment` / `CrossMentorAccessGrant`) allowing a grantee mentor to view another mentor's interns.
- **ADM-04**: Configure `CertificateTemplate` (organisation name, program title, body text, signatory name/title, accent color) and `SiteSetting` / `WebsiteBranding` (swappable logo across all views).
- **ADM-05**: View filterable system-wide `ActivityLog` audit trail.

### HR Module (`HR-xx`)
- **HR-01**: HR dashboard with KPI cards, mentor-wise intern distribution, and dedicated certification approval section.
- **HR-02**: Register interns manually or via CSV/Excel import with automatic `firstname.lastname` username and `InternName+CourseCode` temporary password generation, plus mandatory first-login password change.
- **HR-03**: Classify interns by `Department` (`HR Analytics`, `Data Analytics`, `Data Science`, `Financial Analytics`, `Healthcare Analytics`, `Other`) and `SourceOption` (`Direct DatGUC`, `BEAT`).
- **HR-04**: Manage `InternshipStructure` (`department`, `source`, `total_duration_months`, `number_of_projects`) and enforce the automated 4-Period (`4 × 1 Month`) allocation rule when `Department = Data Analytics` and `Source = BEAT`.
- **HR-05**: Allocate and reassign Mentors to Interns (`MentorAssignment`).
- **HR-06**: Review `CertificateRequest` rows (`PENDING`), approve (generating PDF & sending email) or reject with reason.
- **HR-07**: Track and export staff and intern `AttendanceRecord` (`Punch-In`, `Punch-Out`, working hours, daily/monthly filters).

### Mentor Module (`MEN-xx`)
- **MEN-01**: Mentor dashboard scoped to assigned interns (plus cross-mentor grants).
- **MEN-02**: Create and edit reusable `Project` templates with `duration_value`, `duration_unit`, `department`, `tools_used`, `instructions`, `data_source`, and private instruction/dataset files.
- **MEN-03**: Create `ProjectAssignment` rows assigning projects to interns with independent `assigned_date` and `due_date`.
- **MEN-04**: Review versioned `Submission` files/notes and record an `Evaluation` (`score 0..100`, `feedback`, decision: `COMPLETED` or `REVISION_REQUIRED`).
- **MEN-05**: Review and approve/reject `ExtensionRequest` rows, automatically updating the assignment's active `due_date` upon approval.
- **MEN-06**: Schedule, reschedule, complete, or cancel `Presentation` sessions with Google Meet links.
- **MEN-07**: Add individual dated `MentorNote` rows on an intern's profile.
- **MEN-08**: Explicitly mark an intern's overall `Internship` as `COMPLETED` (independent of project completion), automatically creating a single `CertificateRequest` for HR approval.

### Intern Module (`INT-xx`)
- **INT-01**: Intern dashboard displaying personal profile, assigned mentor, allocated `InternshipPeriod` rows (`Internship 1..4`), and overall internship vs. project progress.
- **INT-02**: View assigned projects (`ProjectAssignment`), download authorized instruction/dataset files, and submit append-only versioned `Submission` deliverables (`v1, v2, ...`).
- **INT-03**: Request due-date extensions (`ExtensionRequest`) with reason and requested date.
- **INT-04**: View scheduled `Presentation` sessions and dated `MentorNote` feedback.
- **INT-05**: Download approved official PDF completion `Certificate` via an authenticated, authorized endpoint.
- **INT-06**: Record daily `AttendanceRecord` (`Punch-In` and `Punch-Out`) and view personal attendance history.
