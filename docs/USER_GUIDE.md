# Beat Internship Management Portal — Per-Role User Guide

This guide walks each of the four portal roles (**Admin**, **HR Manager**, **Mentor**, and **Intern**) through their daily workflows.

---

## 1. Administrator (`ADMIN`)

Admins govern staff accounts, system catalogs, branding, certificate templates, internship structures, and full audit logs.

1. **Dashboard (`/admin/dashboard`)**: View organisation-wide KPIs, assignment completion donut chart, mentor-wise intern distribution, department & source breakdowns, and today's attendance summary.
2. **HR & Mentor Accounts (`/admin/staff`)**: Create, edit, activate, and deactivate HR Managers and Mentors. *(Note: Per `ADM-03`, Admins cannot create Intern accounts; only HR registers Interns.)*
3. **Cross-Mentor Access Grants (`/admin/grants`)**: Temporarily authorise a Grantee Mentor to inspect another Owner Mentor's interns and revoke grants when no longer needed.
4. **Departments & Source Options (`/admin/catalogs`)**: Maintain the 6 canonical Departments (`HR Analytics`, `Data Analytics`, `Data Science`, `Financial Analytics`, `Healthcare Analytics`, `Other`) and configurable Source options (`Direct DatGUC`, `BEAT`).
5. **Internship Structures (`/admin/structures`)**: Full CRUD (`Add`, `Edit`, `Delete`) over duration & planned project counts per Department/Source, with **Actual vs. Planned** project tracking.
6. **Certificate Template (`/admin/template`) & Records (`/admin/certificates`)**: Configure Organisation Name, Program Title, Body Text, Authorised Signatory Name/Title, and Accent Colour used for PDF generation; audit all issued certificates.
7. **Branding & Theme (`/admin/branding`, `/admin/theme`)**: Upload organisation logos (propagating to Header, Login, Favicon, HTML Emails, and Certificate PDFs) or drop a file at `assets/logo.png`; draft, preview, and publish themes.
8. **Activity Audit Logs (`/admin/logs`) & Email Delivery Logs (`/admin/email-logs`)**: Filter immutable audit entries by role, action, entity, or search term; inspect `EmailLog` delivery status and retry failed emails.

---

## 2. HR Manager (`HR`)

HR Managers onboard interns, manage mentor allocations, approve certificates, monitor attendance, and adjust internship structures.

1. **Dashboard (`/hr/dashboard`)**: Monitor KPIs, mentor-wise intern distribution, department/source breakdown, today's attendance strip, and the **Pending Certificate Approvals** queue.
2. **Register & Manage Interns (`/hr/interns`, `/hr/interns/add`, `/hr/interns/import`)**:
   - Register individual interns with Name, Phone 1, Phone 2 (optional), unique Email, Address, Educational Qualification, Department, and Source — or bulk-import via CSV/Excel.
   - Accounts are auto-created with temporary credentials, welcome email, and mandatory first-login password change.
   - `Data Analytics + BEAT` automatically generates **4 consecutive 1-month periods** (`Internship 1`–`Internship 4`). Editing Department/Source regenerates periods only before any period starts.
3. **Assign & Reassign Mentors (`/hr/interns`, `/hr/mentors`)**: Assign or reassign mentors with no upper cap; mentor intern counts update automatically and both parties receive notifications.
4. **Internship Structures (`/hr/structures`)**: View and edit duration/project counts (add/delete reserved for Admin).
5. **Certificate Approvals (`/hr/certificates`)**: Review Mentor-completed internship/period requests, click **Approve** (generates private PDF + sends branded approval email) or **Reject** with feedback.
6. **Attendance Reports & Corrections (`/hr/attendance`)**: Filter by role, user, and date range; inspect **Sessions Log**, **Daily Summary**, and **Monthly Summary**; export CSV/Excel; flag forgotten punch-outs; perform manual corrections with a mandatory audit-logged reason.

---

## 3. Mentor / Team Lead (`MENTOR`)

Mentors author reusable projects, assign work, review versioned submissions, handle extensions/presentations, record dated notes, and complete internships.

1. **Dashboard (`/mentor/dashboard`)**: Strictly scoped to your own assigned interns — KPIs, completion chart, department/source breakdown, and today's attendance summary for your interns.
2. **Create Reusable Projects (`/mentor/projects`)**: Define Title, Department, Duration (`number + days/weeks/months`), multi-select Tools, Instructions, Data Source (file/API/DB/text), and PDF-only Instruction Document. Mentors edit/delete only their own projects.
3. **My Interns (`/mentor/interns`)**: Inspect your assigned roster (plus Admin-granted cross-mentor interns), view full `MEN-11` profiles, all 4 `InternshipPeriod` cards for BEAT Data Analytics interns, add permanent dated **Mentor Notes**, and click **Mark Period Completed & Request Certificate** (or overall completion for single-period interns).
4. **Project Assignments & Evaluation (`/mentor/assignments`)**: Assign any project to multiple interns (default due date = assigned date + project duration, validated against period dates per `MEN-16`); review append-only submission versions (`v1, v2, ...`); score `0–100` and mark **Completed** or **Revision Required**.
5. **Extension Requests (`/mentor/extensions`) & Presentations (`/mentor/presentations`)**: Approve (updating active due date) or reject extension requests; schedule, reschedule, or cancel Google Meet presentations.

---

## 4. Intern (`INTERN`)

Interns track assigned deliverables, upload versioned submissions, request extensions, attend scheduled presentations, log attendance, and download verified PDF certificates.

1. **First Login (`/login` → `/change-password`)**: Sign in with your registered email/username and temporary password; you are prompted to set a strong personal password before accessing your dashboard.
2. **My Profile & Stats (`/intern/dashboard`)**: View your Department, Source, assigned Mentor, allocated Internship Periods (`Internship 1..4` for BEAT), dated Mentor Notes, and progress stats.
3. **Assigned Projects (`/intern/projects`)**: View assigned projects with duration and due date, download authorised instruction PDFs and datasets, upload timestamped deliverables (resubmitting creates `v2`, `v3` without overwriting previous versions), view evaluation scores/feedback, and request deadline extensions.
4. **Presentations (`/intern/presentations`)**: View scheduled/rescheduled/cancelled presentations and open Google Meet links.
5. **Attendance (`/intern/attendance` & Header Live Widget)**: Click **Punch In** / **Punch Out** from the header timer or Attendance page and inspect your personal history.
6. **My Certificates (`/intern/certificate`)**: Track certification status per period and download officially approved PDF certificates (all 4 separate 1-month certificates for BEAT Data Analytics interns).
7. **Notification Centre (`/notifications`)**: View full in-portal notification history, filter by Read/Unread or category, and mark items read/unread.
