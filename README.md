# Beat Internship Management Portal

Production **Role-Based Internship Management Portal** built with **Django 5 + Django REST Framework**, **PostgreSQL** (SQLite in dev), **React + Vite + Tailwind CSS**, **Celery + Redis**, **ReportLab/WeasyPrint** PDF generation, and **private RBAC file storage**.

---

## Key Capabilities
- **4 Strict Roles (Server-Side RBAC)**: `ADMIN`, `HR`, `MENTOR`, and `INTERN` with JWT auth, 5-attempt login rate limiting, and mandatory first-login password change.
- **Data-Driven Allocation & BEAT 4×1-Month Track**: Automatically splits `Department = Data Analytics` + `Source = BEAT` into **4 consecutive 1-month `InternshipPeriod` records** (leap-year & month-end safe, zero gaps/overlaps) with **4 independent certificates**, while all other combinations read from `InternshipStructure`.
- **Reusable Projects & Append-Only Delivery Workflow**: Separate `Project` and `ProjectAssignment` entities, PDF-only instructions, auto-calculated due dates validated against period boundaries (`MEN-16`), 8-state status machine, append-only versioned `Submission` rows (`v1, v2, ...`), immutable `Evaluation` (`0–100`), deadline `ExtensionRequest`, Google Meet `PresentationSchedule`, and dated `MentorNote` records.
- **Completion & Certificates**: Mentor-only completion (independent of project completion), idempotent `CertificateRequest` creation, HR approval/rejection, Admin-configurable `CertificateTemplate` with embedded brand logo, and private authorised PDF downloads.
- **Central Domain-Event Notifications & Reminders**: Single deterministic `event_id` creates one in-portal `Notification` + one branded HTML `EmailLog` per recipient (zero duplicates), with daily 09:00 AM (`Asia/Kolkata`) reminders using each assignment's **current approved due date**, per-user Notification Centre, and `EmailLog` retry console.
- **Attendance Tracking**: Role-configurable Punch-In/Out (`ATTENDANCE_ENABLED_ROLES`), server-side timestamps, live header timer, overnight shift accuracy, forgotten punch-out flagging/auto-close, HR/Admin Daily & Monthly reports, CSV/Excel export, and audit-logged manual corrections with mandatory reason.
- **WCAG AA Accessibility & Branding**: Lighthouse **Accessibility 100**, **SEO 100**, **Performance 99**, drop-in `/assets/logo.*` or Admin Branding Settings synced to Header, Login, Favicon, Emails, and Certificate PDFs.

---

## Quick Start (Local Development)

### 1. Backend (Django 5 + DRF)
```bash
cd backend
cp .env.example .env
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py runserver 0.0.0.0:8000
```

### 2. Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. API Swagger UI is available at `http://localhost:8000/api/docs/` and OpenAPI JSON at `http://localhost:8000/api/schema/`.

### 3. Seeded Demo Accounts (`python manage.py seed_data`)
| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `admin123` |
| HR Manager | `hr_manager` | `hr123` |
| Mentor (Team Lead) | `lead_mentor` | `mentor123` |
| Intern (Data Analytics + BEAT 4×1M) | `intern_emma` | `intern123` |

---

## Production Deployment (Docker Compose)
```bash
cp backend/.env.example backend/.env
# Fill strong SECRET_KEY, DB_PASSWORD, SMTP credentials, ALLOWED_HOSTS, CORS_ALLOWED_ORIGINS
docker compose up -d --build
```
See [docs/DEPLOYMENT_AND_BACKUP.md](docs/DEPLOYMENT_AND_BACKUP.md) for full production settings, PostgreSQL/media backup & restore scripts, and health checks.

---

## Testing & Verification
```bash
# Full backend test suite (21 automated end-to-end, RBAC, security, N+1 & workflow suites)
cd backend && python manage.py test portal -v 2

# Frontend lint & production build
cd frontend && npm run lint && npm run build
```

---

## Documentation Index
- [Requirements Specification](docs/REQUIREMENTS.md)
- [Normalized Data Model & ERD](docs/DATA_MODEL.md)
- [Per-Role User Guide (Admin, HR, Mentor, Intern)](docs/USER_GUIDE.md)
- [Deployment, Production Hardening & Backup Runbook](docs/DEPLOYMENT_AND_BACKUP.md)
- [Phase-by-Phase Progress Log](docs/PROGRESS.md)
- [Complete Requirement Traceability Matrix](docs/TRACEABILITY.md)
- [Drop-In Logo Asset Guide](assets/README.md)
