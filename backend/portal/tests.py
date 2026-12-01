from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from datetime import timedelta
from .models import (
    User, UserRole, Project, ProjectAssignment, ProjectAssignmentStatus,
    ExtensionRequest, PresentationSchedule, Certificate, Notification
)
from .tasks import send_daily_deadline_reminders


class InternshipPortalEndToEndTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.admin = User.objects.create_user(
            username="admin_test", email="admin@test.local", password="password123", role=UserRole.ADMIN
        )
        self.hr = User.objects.create_user(
            username="hr_test", email="hr@test.local", password="password123", role=UserRole.HR
        )
        self.mentor = User.objects.create_user(
            username="mentor_test",
            email="mentor@test.local",
            password="password123",
            role=UserRole.MENTOR,
            first_name="David",
            last_name="Mentor",
            phone="+1 555-0100",
        )
        self.intern = User.objects.create_user(
            username="intern_test",
            email="intern@test.local",
            password="password123",
            role=UserRole.INTERN,
            first_name="Emma",
            last_name="Intern",
            assigned_mentor=self.mentor,
        )

    def test_openapi_schema_and_swagger_docs_endpoints(self):
        res_schema = self.client.get("/api/schema/")
        self.assertEqual(res_schema.status_code, 200)
        self.assertEqual(res_schema.json()["openapi"], "3.0.3")

        res_docs = self.client.get("/api/docs/")
        self.assertEqual(res_docs.status_code, 200)

    def test_rbac_enforcement_across_roles(self):
        # Unauthenticated request rejected
        self.assertEqual(self.client.get("/api/hr/dashboard/").status_code, 401)

        # Intern cannot access HR or Mentor endpoints, nor escalate own role via PATCH /api/auth/me/
        self.client.force_authenticate(user=self.intern)
        self.assertEqual(self.client.get("/api/hr/dashboard/").status_code, 403)
        self.assertEqual(self.client.get("/api/mentor/dashboard/").status_code, 403)
        self.assertEqual(self.client.get("/api/intern/profile/").status_code, 200)
        me_patch = self.client.patch("/api/auth/me/", {"role": "ADMIN"}, format="json")
        self.assertEqual(me_patch.status_code, 200)
        self.intern.refresh_from_db()
        self.assertEqual(self.intern.role, UserRole.INTERN)

        # Mentor cannot assign a project to an intern belonging to another mentor
        other_mentor = User.objects.create_user(
            username="other_mentor", email="other@test.local", password="password123", role=UserRole.MENTOR
        )
        proj = Project.objects.create(created_by=other_mentor, title="P", instructions="I")
        self.client.force_authenticate(user=other_mentor)
        cross_assign = self.client.post(
            "/api/mentor/assignments/",
            {"project": proj.id, "intern": self.intern.id, "due_date": str(timezone.now().date())},
            format="json",
        )
        self.assertEqual(cross_assign.status_code, 403)

    def test_hr_mentor_and_intern_full_crud(self):
        self.client.force_authenticate(user=self.hr)

        # 1. HR Creates a new Mentor
        m_res = self.client.post(
            "/api/hr/mentors/",
            {
                "username": "new_mentor",
                "password": "password123",
                "first_name": "Noah",
                "last_name": "Lead",
                "email": "noah@test.local",
                "phone": "9998887776",
            },
            format="json",
        )
        self.assertEqual(m_res.status_code, 201)
        new_mentor_id = m_res.data["id"]

        # 2. HR Updates Mentor
        u_res = self.client.patch(
            f"/api/hr/mentors/{new_mentor_id}/",
            {"phone": "1112223334"},
            format="json",
        )
        self.assertEqual(u_res.status_code, 200)
        self.assertEqual(u_res.data["phone"], "1112223334")

        # 3. HR Registers a new Intern
        i_res = self.client.post(
            "/api/hr/interns/",
            {
                "username": "new_intern",
                "first_name": "Aarav",
                "last_name": "Sharma",
                "email": "aarav@test.local",
                "phone": "9876543210",
                "address": "Kochi",
                "education_qualification": "B.Tech",
                "source": "Direct",
                "assigned_mentor": new_mentor_id,
            },
            format="json",
        )
        self.assertEqual(i_res.status_code, 201)
        new_intern_id = i_res.data["id"]
        self.assertEqual(User.objects.get(id=new_mentor_id).assigned_intern_count, 1)

        # 4. HR Updates Intern
        iu_res = self.client.patch(
            f"/api/hr/interns/{new_intern_id}/",
            {"education_qualification": "M.Tech Data Science"},
            format="json",
        )
        self.assertEqual(iu_res.status_code, 200)
        self.assertEqual(iu_res.data["education_qualification"], "M.Tech Data Science")

        # 5. HR Deletes Intern and Mentor
        self.assertEqual(self.client.delete(f"/api/hr/interns/{new_intern_id}/").status_code, 204)
        self.assertEqual(self.client.delete(f"/api/hr/mentors/{new_mentor_id}/").status_code, 204)

    def test_project_lifecycle_reminders_and_certificate_pdf_generation(self):
        # Mentor creates project and assigns to intern due tomorrow
        self.client.force_authenticate(user=self.mentor)
        p_res = self.client.post(
            "/api/mentor/projects/",
            {
                "title": "Sales Forecasting",
                "tools_used": ["Python", "SQL"],
                "instructions": "Forecast Q4 sales",
                "data_source_type": "DATABASE",
                "data_source_description": "postgres://db/sales",
            },
            format="json",
        )
        self.assertEqual(p_res.status_code, 201)
        project_id = p_res.data["id"]

        tomorrow = timezone.now().date() + timedelta(days=1)
        a_res = self.client.post(
            "/api/mentor/assignments/",
            {
                "project": project_id,
                "intern": self.intern.id,
                "assigned_date": str(timezone.now().date()),
                "due_date": str(tomorrow),
            },
            format="json",
        )
        self.assertEqual(a_res.status_code, 201)
        assignment_id = a_res.data["id"]

        # Daily 09:00 AM reminder task finds assignment due tomorrow and notifies intern
        reminder_stats = send_daily_deadline_reminders()
        self.assertEqual(reminder_stats["sent"], 1)
        self.assertTrue(
            Notification.objects.filter(recipient=self.intern, notification_type="DEADLINE_REMINDER").exists()
        )

        # Score out of bounds (-1 or 105) is rejected with 400
        bad_ev = self.client.post(
            f"/api/mentor/assignments/{assignment_id}/evaluate/",
            {"score": 105, "evaluation_notes": "Invalid score"},
            format="json",
        )
        self.assertEqual(bad_ev.status_code, 400)

        # Mentor evaluates assignment as completed
        ev_res = self.client.post(
            f"/api/mentor/assignments/{assignment_id}/evaluate/",
            {"score": 96, "evaluation_notes": "Excellent forecasting model", "mark_completed": True},
            format="json",
        )
        self.assertEqual(ev_res.status_code, 200)
        self.assertEqual(ProjectAssignment.objects.get(id=assignment_id).status, ProjectAssignmentStatus.COMPLETED)

        # Mentor marks overall internship completed -> triggers unique PENDING certificate request for HR
        comp_res = self.client.post(f"/api/mentor/interns/{self.intern.id}/complete-internship/")
        self.assertEqual(comp_res.status_code, 201)
        cert_id = comp_res.data["id"]

        # Duplicate completion call is rejected (prevents duplicate certificate requests)
        dup_res = self.client.post(f"/api/mentor/interns/{self.intern.id}/complete-internship/")
        self.assertEqual(dup_res.status_code, 400)

        self.client.force_authenticate(user=self.hr)
        app_res = self.client.post(f"/api/hr/certificates/{cert_id}/approve/")
        self.assertEqual(app_res.status_code, 200)
        cert = Certificate.objects.get(id=cert_id)
        self.assertEqual(cert.status, "APPROVED")
        self.assertIsNotNone(cert.certificate_number)
        self.assertTrue(bool(cert.certificate_file))

    def test_website_branding_and_theme_lifecycle(self):
        # 1. Public config endpoint accessible without authentication
        pub_res = self.client.get("/api/public/website-config/")
        self.assertEqual(pub_res.status_code, 200)
        self.assertEqual(pub_res.data["branding"]["site_name"], "Beat Internship Portal")
        self.assertEqual(pub_res.data["theme"]["theme_name"], "Beat Brand Indigo")
        self.assertEqual(pub_res.data["theme"]["primary_color"], "#4C3D9F")

        # 2. Non-admin users (HR, Mentor, Intern) cannot access admin branding/theme APIs
        self.client.force_authenticate(user=self.hr)
        self.assertEqual(self.client.get("/api/admin/branding/").status_code, 403)
        self.assertEqual(self.client.get("/api/admin/theme/").status_code, 403)

        # 3. Admin saves a draft theme -> must NOT affect public website config
        self.client.force_authenticate(user=self.admin)
        draft_res = self.client.post(
            "/api/admin/theme/draft/",
            {
                "theme_name": "Royal Purple",
                "primary_color": "#7C3AED",
                "secondary_color": "#6D28D9",
                "font_family": "Poppins",
            },
            format="json",
        )
        self.assertEqual(draft_res.status_code, 200)
        self.assertEqual(draft_res.data["draft"]["primary_color"], "#7C3AED")

        pub_after_draft = self.client.get("/api/public/website-config/")
        self.assertEqual(pub_after_draft.data["theme"]["primary_color"], "#4C3D9F")

        # 4. Admin publishes the theme -> public website config updates immediately
        publish_res = self.client.post(
            "/api/admin/theme/publish/",
            {
                "theme_name": "Royal Purple",
                "primary_color": "#7C3AED",
                "secondary_color": "#6D28D9",
                "font_family": "Poppins",
            },
            format="json",
        )
        self.assertEqual(publish_res.status_code, 200)
        pub_after_publish = self.client.get("/api/public/website-config/")
        self.assertEqual(pub_after_publish.data["theme"]["primary_color"], "#7C3AED")
        self.assertEqual(pub_after_publish.data["theme"]["font_family"], "Poppins")

        # 5. Admin attempts unsafe SVG upload containing <script> -> rejected with 400
        unsafe_res = self.client.post(
            "/api/admin/branding/upload/",
            {
                "variant": "primary_logo",
                "data_url": "data:image/svg+xml,<svg><script>alert(1)</script></svg>",
            },
            format="json",
        )
        self.assertEqual(unsafe_res.status_code, 400)

        # 6. Admin updates valid logo & site name
        valid_res = self.client.post(
            "/api/admin/branding/upload/",
            {
                "variant": "primary_logo",
                "data_url": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
            },
            format="json",
        )
        self.assertEqual(valid_res.status_code, 200)
        self.assertTrue(valid_res.data["branding"]["primary_logo"].startswith("data:image/png;base64,"))

        # 7. Admin resets logo and theme to default
        reset_logo = self.client.delete("/api/admin/branding/logo/", {"variant": "all"}, format="json")
        self.assertEqual(reset_logo.status_code, 200)
        self.assertEqual(reset_logo.data["branding"]["primary_logo"], "/beat-logo.png")

        reset_theme = self.client.post("/api/admin/theme/reset/")
        self.assertEqual(reset_theme.status_code, 200)
        self.assertEqual(reset_theme.data["theme"]["primary_color"], "#4C3D9F")

    def test_hr_intern_management_and_csv_excel_bulk_import_suite(self):
        import io
        import openpyxl
        from django.core.files.uploadedfile import SimpleUploadedFile

        # 14. Verify HR permissions (Intern and Mentor cannot access HR import/export endpoints)
        self.client.force_authenticate(user=self.intern)
        self.assertEqual(self.client.get("/api/hr/interns/import/history/").status_code, 403)
        self.assertEqual(self.client.get("/api/hr/interns/export/").status_code, 403)

        self.client.force_authenticate(user=self.hr)

        # 1. Add one intern manually with all new fields
        manual_res = self.client.post(
            "/api/hr/interns/",
            {
                "full_name": "Priya Nair",
                "email": "priya.nair@test.local",
                "phone": "+91 9876543210",
                "gender": "Female",
                "college": "IIT Madras",
                "course": "B.Tech Data Science",
                "department": "Data Analytics",
                "source": "Direct DatGUC",
                "internship_role": "Data Analytics Intern",
                "start_date": "2026-06-01",
                "end_date": "2026-08-24",
                "assigned_mentor": self.mentor.id,
                "hr_contact": self.hr.id,
                "status": "Active",
                "address": "Chennai, TN",
            },
            format="json",
        )
        self.assertEqual(manual_res.status_code, 201)
        self.assertTrue(manual_res.data["intern_code"].startswith("INT-"))
        self.assertIn("12 weeks", manual_res.data["internship_duration"])
        self.assertEqual(manual_res.data["status"], "Active")

        # Change Status action
        status_res = self.client.post(
            f"/api/hr/interns/{manual_res.data['id']}/change-status/",
            {"status": "Onboarding"},
            format="json",
        )
        self.assertEqual(status_res.status_code, 200)
        self.assertEqual(status_res.data["status"], "Onboarding")

        # 2. Import 10 interns through CSV
        csv_lines = [
            "Full Name,Email,Phone,Gender,College,Course,Department,Internship Role,Start Date,End Date,Assigned Mentor,Status,Address"
        ]
        for idx in range(1, 11):
            csv_lines.append(
                f"CSV Intern {idx},csv_intern_{idx}@test.local,+1 555-01{idx:02d},Male,MIT,M.S. Analytics,Data Analytics,Data Analyst Intern,2026-07-01,2026-09-30,David Mentor,Active,Boston MA"
            )
        csv_file = SimpleUploadedFile(
            "ten_interns.csv",
            "\n".join(csv_lines).encode("utf-8"),
            content_type="text/csv",
        )
        prev_csv = self.client.post("/api/hr/interns/import/preview/", {"file": csv_file}, format="multipart")
        self.assertEqual(prev_csv.status_code, 200)
        self.assertEqual(prev_csv.data["total_records"], 10)
        self.assertEqual(prev_csv.data["validation"]["valid_count"], 10)

        conf_csv = self.client.post(
            "/api/hr/interns/import/confirm/",
            {
                "rows": prev_csv.data["raw_rows"],
                "column_mapping": prev_csv.data["column_mapping"],
                "file_name": "ten_interns.csv",
                "file_type": "CSV",
                "skip_invalid": True,
                "duplicate_action": "skip",
            },
            format="json",
        )
        self.assertEqual(conf_csv.status_code, 200)
        self.assertEqual(conf_csv.data["successful_records"], 10)

        # 3. Import 100 interns through Excel (.xlsx)
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append([
            "Full Name", "Email", "Phone", "College", "Course",
            "Department", "Internship Role", "Start Date", "End Date",
            "Assigned Mentor", "Status"
        ])
        for idx in range(1, 101):
            ws.append([
                f"Excel Intern {idx}",
                f"excel_intern_{idx}@test.local",
                f"+1 555-80{idx:03d}",
                "Stanford University",
                "B.S. Computer Science",
                "Software Engineering",
                "SWE Intern",
                "2026-06-15",
                "2026-09-15",
                "David Mentor",
                "Selected",
            ])
        xlsx_buf = io.BytesIO()
        wb.save(xlsx_buf)
        xlsx_buf.seek(0)
        xlsx_file = SimpleUploadedFile(
            "hundred_interns.xlsx",
            xlsx_buf.read(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        prev_xlsx = self.client.post("/api/hr/interns/import/preview/", {"file": xlsx_file}, format="multipart")
        self.assertEqual(prev_xlsx.status_code, 200)
        self.assertEqual(prev_xlsx.data["total_records"], 100)
        self.assertEqual(prev_xlsx.data["validation"]["valid_count"], 100)

        conf_xlsx = self.client.post(
            "/api/hr/interns/import/confirm/",
            {
                "rows": prev_xlsx.data["raw_rows"],
                "column_mapping": prev_xlsx.data["column_mapping"],
                "file_name": "hundred_interns.xlsx",
                "file_type": "XLSX",
                "skip_invalid": True,
                "duplicate_action": "skip",
            },
            format="json",
        )
        self.assertEqual(conf_xlsx.status_code, 200)
        self.assertEqual(conf_xlsx.data["successful_records"], 100)

        # 4, 5, 6, 7, 8, 9, 11, 15. Test different column headings, missing fields, duplicate emails,
        # invalid email format, incorrect date format, start > end date, transactional abort, and skip_invalid
        mixed_rows = [
            # Row 1: Valid with custom column headings
            {
                "Candidate Name": "Custom Header Intern",
                "Candidate Email": "custom.header@test.local",
                "Mobile Number": "+1 555-9001",
                "University": "UC Berkeley",
                "Degree": "M.S. AI",
                "Domain": "Artificial Intelligence & ML",
                "Track": "ML Intern",
                "Joining Date": "2026-07-01",
                "Completion Date": "2026-10-01",
                "Team Lead": "David Mentor",
                "Current Status": "Onboarding",
            },
            # Row 2: Missing required fields (missing email and phone)
            {
                "Candidate Name": "Missing Fields User",
                "Candidate Email": "",
                "Mobile Number": "",
                "Domain": "Data Analytics",
            },
            # Row 3: In-file duplicate email (same as Row 1)
            {
                "Candidate Name": "Duplicate In File",
                "Candidate Email": "custom.header@test.local",
                "Mobile Number": "+1 555-9002",
                "Domain": "Data Analytics",
            },
            # Row 4: Invalid email address
            {
                "Candidate Name": "Bad Email User",
                "Candidate Email": "not-an-email-address",
                "Mobile Number": "+1 555-9003",
                "Domain": "Data Analytics",
            },
            # Row 5: Incorrect date format and start > end date
            {
                "Candidate Name": "Bad Date User",
                "Candidate Email": "baddate@test.local",
                "Mobile Number": "+1 555-9004",
                "Domain": "Data Analytics",
                "Joining Date": "2026-12-01",
                "Completion Date": "2026-06-01",
            },
            # Row 6: Existing DB duplicate (priya.nair@test.local)
            {
                "Candidate Name": "Priya Nair Updated",
                "Candidate Email": "priya.nair@test.local",
                "Mobile Number": "+91 9876500000",
                "University": "IIT Bombay",
                "Degree": "M.Tech AI",
                "Domain": "Artificial Intelligence & ML",
                "Current Status": "Active",
            },
        ]

        val_res = self.client.post(
            "/api/hr/interns/import/validate/",
            {"rows": mixed_rows},
            format="json",
        )
        self.assertEqual(val_res.status_code, 200)
        self.assertEqual(val_res.data["total_records"], 6)
        self.assertEqual(val_res.data["valid_count"], 1)
        self.assertEqual(val_res.data["invalid_count"], 4)
        self.assertEqual(val_res.data["in_file_duplicate_count"], 1)
        self.assertEqual(val_res.data["db_duplicate_count"], 1)
        self.assertEqual(val_res.data["missing_required_count"], 1)

        # 15. Verify failed import with skip_invalid=False does NOT create partial records
        count_before_abort = User.objects.filter(role=UserRole.INTERN).count()
        abort_res = self.client.post(
            "/api/hr/interns/import/confirm/",
            {
                "rows": mixed_rows,
                "file_name": "mixed_abort.csv",
                "file_type": "CSV",
                "skip_invalid": False,
                "duplicate_action": "skip",
            },
            format="json",
        )
        self.assertEqual(abort_res.status_code, 400)
        self.assertEqual(User.objects.filter(role=UserRole.INTERN).count(), count_before_abort)

        # 9 & 11. Import with skip_invalid=True and duplicate_action='skip' -> imports 1 valid, skips 1 DB dup, fails 4 with error report
        skip_res = self.client.post(
            "/api/hr/interns/import/confirm/",
            {
                "rows": mixed_rows,
                "file_name": "mixed_skip.csv",
                "file_type": "CSV",
                "skip_invalid": True,
                "duplicate_action": "skip",
            },
            format="json",
        )
        self.assertEqual(skip_res.status_code, 200)
        self.assertEqual(skip_res.data["successful_records"], 1)
        self.assertEqual(skip_res.data["skipped_records"], 1)
        self.assertEqual(skip_res.data["failed_records"], 4)
        self.assertEqual(len(skip_res.data["failed_rows"]), 4)
        self.assertTrue(all("error_reason" in r for r in skip_res.data["failed_rows"]))

        # 10. Update existing records requires explicit confirmation
        unconfirmed_update = self.client.post(
            "/api/hr/interns/import/confirm/",
            {
                "rows": [mixed_rows[5]],
                "file_name": "update_priya.csv",
                "file_type": "CSV",
                "skip_invalid": True,
                "duplicate_action": "update",
                "confirm_update_existing": False,
            },
            format="json",
        )
        self.assertEqual(unconfirmed_update.status_code, 400)

        confirmed_update = self.client.post(
            "/api/hr/interns/import/confirm/",
            {
                "rows": [mixed_rows[5]],
                "file_name": "update_priya.csv",
                "file_type": "CSV",
                "skip_invalid": True,
                "duplicate_action": "update",
                "confirm_update_existing": True,
            },
            format="json",
        )
        self.assertEqual(confirmed_update.status_code, 200)
        self.assertEqual(confirmed_update.data["updated_records"], 1)
        priya_db = User.objects.get(email="priya.nair@test.local")
        self.assertEqual(priya_db.college, "IIT Bombay")

        # 12. View import history
        hist_res = self.client.get("/api/hr/interns/import/history/")
        self.assertEqual(hist_res.status_code, 200)
        self.assertGreaterEqual(len(hist_res.data), 4)

        # 13. Export intern records (CSV & XLSX)
        exp_csv = self.client.get("/api/hr/interns/export/?format=csv")
        self.assertEqual(exp_csv.status_code, 200)
        self.assertIn("text/csv", exp_csv["Content-Type"])
        self.assertIn("Priya Nair Updated", exp_csv.content.decode("utf-8"))

        exp_xlsx = self.client.get("/api/hr/interns/export/?format=xlsx")
        self.assertEqual(exp_xlsx.status_code, 200)
        self.assertIn("spreadsheetml.sheet", exp_xlsx["Content-Type"])

    def test_automatic_intern_account_creation_credentials_and_first_login_flow(self):
        self.client.force_authenticate(user=self.hr)

        # 1. Preview credentials before account creation
        prev = self.client.post(
            "/api/hr/interns/preview-credentials/",
            {
                "fullName": "Aleena Mathew",
                "courseName": "Python Full Stack Development",
                "courseCode": "PYFS01",
            },
            format="json",
        )
        self.assertEqual(prev.status_code, 200)
        self.assertEqual(prev.data["username"], "aleena.mathew")
        self.assertEqual(prev.data["temporary_password"], "AleenaMathewPYFS01")

        # 2. HR confirms creation of Aleena Mathew -> username: aleena.mathew, temp password: AleenaMathewPYFS01
        c1 = self.client.post(
            "/api/hr/interns/",
            {
                "fullName": "Aleena Mathew",
                "email": "aleena.mathew@test.local",
                "phone": "+91 9847000001",
                "courseName": "Python Full Stack Development",
                "courseCode": "PYFS01",
                "batch": "Batch 2026-A",
                "joiningDate": "2026-06-01",
                "duration": "12 weeks",
                "status": "Active",
            },
            format="json",
        )
        self.assertEqual(c1.status_code, 201)
        self.assertEqual(c1.data["username"], "aleena.mathew")
        self.assertEqual(c1.data["generated_credentials"]["temporary_password"], "AleenaMathewPYFS01")
        self.assertTrue(c1.data["mustChangePassword"])
        self.assertNotIn("password", c1.data)

        # Verify password is hashed in DB, not plain text
        aleena_user = User.objects.get(username="aleena.mathew")
        self.assertNotEqual(aleena_user.password, "AleenaMathewPYFS01")
        self.assertTrue(aleena_user.check_password("AleenaMathewPYFS01"))

        # 3. Duplicate names automatically append sequential numbers: aleena.mathew1, aleena.mathew2
        c2 = self.client.post(
            "/api/hr/interns/",
            {
                "fullName": "Aleena Mathew",
                "email": "aleena.mathew2@test.local",
                "phone": "+91 9847000002",
                "courseName": "Digital Marketing",
                "courseCode": "DM01",
                "batch": "Batch 2026-B",
            },
            format="json",
        )
        self.assertEqual(c2.status_code, 201)
        self.assertEqual(c2.data["username"], "aleena.mathew1")
        self.assertEqual(c2.data["generated_credentials"]["temporary_password"], "AleenaMathewDM01")

        c3 = self.client.post(
            "/api/hr/interns/",
            {
                "fullName": "Aleena Mathew",
                "email": "aleena.mathew3@test.local",
                "phone": "+91 9847000003",
                "courseName": "Data Analytics",
                "courseCode": "DA01",
                "batch": "Batch 2026-B",
            },
            format="json",
        )
        self.assertEqual(c3.status_code, 201)
        self.assertEqual(c3.data["username"], "aleena.mathew2")

        # 4. Intern logs in with generated credentials -> must_change_password is True
        self.client.force_authenticate(user=None)
        login_res = self.client.post(
            "/api/auth/login/",
            {"username": "aleena.mathew", "password": "AleenaMathewPYFS01"},
            format="json",
        )
        self.assertEqual(login_res.status_code, 200)
        self.assertTrue(login_res.data["must_change_password"])

        # 5. First-login password change: cannot reuse Name+CourseCode, must set new password
        self.client.force_authenticate(user=aleena_user)
        reuse_res = self.client.post(
            "/api/auth/change-password/",
            {
                "current_password": "AleenaMathewPYFS01",
                "new_password": "AleenaMathewPYFS01",
                "confirm_password": "AleenaMathewPYFS01",
            },
            format="json",
        )
        self.assertEqual(reuse_res.status_code, 400)

        change_res = self.client.post(
            "/api/auth/change-password/",
            {
                "current_password": "AleenaMathewPYFS01",
                "new_password": "SecureNewPass#2026",
                "confirm_password": "SecureNewPass#2026",
            },
            format="json",
        )
        self.assertEqual(change_res.status_code, 200)
        self.assertFalse(change_res.data["must_change_password"])

        # 6. HR deactivates intern -> login is blocked with 403; HR reactivates & resets password
        self.client.force_authenticate(user=self.hr)
        deact_res = self.client.post(
            f"/api/hr/interns/{aleena_user.id}/toggle-active/",
            {"status": "Inactive"},
            format="json",
        )
        self.assertEqual(deact_res.status_code, 200)
        self.assertEqual(deact_res.data["status"], "Inactive")

        self.client.force_authenticate(user=None)
        blocked_login = self.client.post(
            "/api/auth/login/",
            {"username": "aleena.mathew", "password": "SecureNewPass#2026"},
            format="json",
        )
        self.assertEqual(blocked_login.status_code, 403)

        self.client.force_authenticate(user=self.hr)
        self.client.post(f"/api/hr/interns/{aleena_user.id}/toggle-active/", {"status": "Active"}, format="json")
        reset_res = self.client.post(f"/api/hr/interns/{aleena_user.id}/reset-password/")
        self.assertEqual(reset_res.status_code, 200)
        self.assertEqual(reset_res.data["temporary_password"], "AleenaMathewPYFS01")
        self.assertTrue(reset_res.data["must_change_password"])

    def test_attendance_structure_project_duration_and_beat_4_period_allocation(self):
        from .models import StaffAttendance, InternshipStructure, InternshipPeriod

        # --- A. STAFF ATTENDANCE (Punch-In, Punch-Out, Duplicate Prevention, RBAC) ---
        for staff_user in [self.hr, self.mentor, self.intern]:
            self.client.force_authenticate(user=staff_user)

            # Punch-out before punch-in -> rejected with 400
            bad_out = self.client.post("/api/attendance/punch-out/")
            self.assertEqual(bad_out.status_code, 400)

            # Valid punch-in -> 201
            in_res = self.client.post("/api/attendance/punch-in/", {"notes": "Morning shift"}, format="json")
            self.assertEqual(in_res.status_code, 201)
            self.assertEqual(in_res.data["status"], "Present")
            self.assertIsNotNone(in_res.data["punch_in_time"])
            self.assertIsNone(in_res.data["punch_out_time"])

            # Duplicate active punch-in -> rejected with 400
            dup_in = self.client.post("/api/attendance/punch-in/")
            self.assertEqual(dup_in.status_code, 400)

            # Valid punch-out -> 200 with calculated working hours
            out_res = self.client.post("/api/attendance/punch-out/")
            self.assertEqual(out_res.status_code, 200)
            self.assertIsNotNone(out_res.data["punch_out_time"])
            self.assertIsNotNone(out_res.data["total_hours"])

        # RBAC: Intern only sees their own attendance; HR sees all 3 staff records + summary
        self.client.force_authenticate(user=self.intern)
        intern_att = self.client.get("/api/attendance/")
        self.assertEqual(intern_att.status_code, 200)
        self.assertEqual(len(intern_att.data["records"]), 1)

        self.client.force_authenticate(user=self.hr)
        hr_att = self.client.get("/api/attendance/")
        self.assertEqual(hr_att.status_code, 200)
        self.assertEqual(len(hr_att.data["records"]), 3)
        self.assertGreaterEqual(hr_att.data["summary"]["present_today"], 3)

        # --- B. INTERNSHIP STRUCTURE MANAGEMENT (Admin full CRUD, HR view & edit) ---
        self.client.force_authenticate(user=self.admin)
        struct_list = self.client.get("/api/internship-structures/")
        self.assertEqual(struct_list.status_code, 200)
        self.assertGreaterEqual(len(struct_list.data), 6)

        # Duplicate structure for (Data Analytics, BEAT) -> rejected with 400
        dup_struct = self.client.post(
            "/api/internship-structures/",
            {
                "department": "Data Analytics",
                "source": "BEAT",
                "total_duration": "4 Months",
                "duration_months": 4,
                "total_projects": 4,
            },
            format="json",
        )
        self.assertEqual(dup_struct.status_code, 400)

        # Create a custom structure for Financial Analytics + BEAT
        new_struct = self.client.post(
            "/api/internship-structures/",
            {
                "department": "Financial Analytics",
                "source": "BEAT",
                "total_duration": "2 Months",
                "duration_months": 2,
                "total_projects": 2,
            },
            format="json",
        )
        self.assertEqual(new_struct.status_code, 201)

        # --- C. PROJECT DURATION MANAGEMENT ---
        self.client.force_authenticate(user=self.hr)
        proj_create = self.client.post(
            "/api/mentor/projects/",
            {
                "title": "Customer Churn Cohort Analytics",
                "description": "1-Month BEAT Data Analytics Period 1 Project",
                "department": "Data Analytics",
                "project_duration": "1 Month",
                "duration_months": 1,
                "duration_days": 30,
            },
            format="json",
        )
        self.assertEqual(proj_create.status_code, 201)
        self.assertEqual(proj_create.data["project_duration"], "1 Month")
        self.assertEqual(proj_create.data["department"], "Data Analytics")

        # --- D. AUTOMATED 4-PERIOD ALLOCATION FOR DATA ANALYTICS + BEAT ---
        beat_intern_res = self.client.post(
            "/api/hr/interns/",
            {
                "full_name": "Rohan Varma",
                "email": "rohan.varma@beat.local",
                "phone": "+91 9847111222",
                "course_name": "Data Analytics Mastery",
                "course_code": "DA01",
                "department": "Data Analytics",
                "source": "BEAT",
                "start_date": "2027-01-01",
                "assigned_mentor": self.mentor.id,
                "status": "Active",
            },
            format="json",
        )
        self.assertEqual(beat_intern_res.status_code, 201)
        self.assertEqual(beat_intern_res.data["department"], "Data Analytics")
        self.assertEqual(beat_intern_res.data["source"], "BEAT")
        self.assertEqual(beat_intern_res.data["duration"], "4 Months")

        periods = beat_intern_res.data["internship_periods"]
        self.assertEqual(len(periods), 4)
        expected_boundaries = [
            (1, "Internship 1", "1 Month", "2027-01-01", "2027-01-31"),
            (2, "Internship 2", "1 Month", "2027-02-01", "2027-02-28"),
            (3, "Internship 3", "1 Month", "2027-03-01", "2027-03-31"),
            (4, "Internship 4", "1 Month", "2027-04-01", "2027-04-30"),
        ]
        for idx, (p_num, p_name, p_dur, s_date, e_date) in enumerate(expected_boundaries):
            self.assertEqual(periods[idx]["period_number"], p_num)
            self.assertEqual(periods[idx]["period_name"], p_name)
            self.assertEqual(periods[idx]["duration"], p_dur)
            self.assertEqual(str(periods[idx]["start_date"]), s_date)
            self.assertEqual(str(periods[idx]["end_date"]), e_date)

        # Sequential Period Guard: Advancing Period 2 to 'Ongoing' while Period 1 is 'Not Started' fails with 400
        period_1_id = periods[0]["id"]
        period_2_id = periods[1]["id"]
        premature_p2 = self.client.patch(
            f"/api/internship-periods/{period_2_id}/",
            {"status": "Ongoing"},
            format="json",
        )
        self.assertEqual(premature_p2.status_code, 400)

        # Admin/HR Override with audit reason succeeds
        override_p2 = self.client.patch(
            f"/api/internship-periods/{period_2_id}/",
            {
                "status": "Ongoing",
                "admin_override": True,
                "override_reason": "Parallel dataset preparation approved by HR",
            },
            format="json",
        )
        self.assertEqual(override_p2.status_code, 200)
        self.assertEqual(override_p2.data["status"], "Ongoing")
        self.assertTrue(override_p2.data["admin_override"])

        # Assign 1-Month project to Period 1 and mark Completed
        complete_p1 = self.client.patch(
            f"/api/internship-periods/{period_1_id}/",
            {
                "project": proj_create.data["id"],
                "status": "Completed",
                "progress_percentage": 100,
                "evaluation_score": 95.0,
            },
            format="json",
        )
        self.assertEqual(complete_p1.status_code, 200)
        self.assertEqual(complete_p1.data["status"], "Completed")
        self.assertIsNotNone(complete_p1.data["completion_date"])

        # --- E. NON-BEAT / OTHER DEPARTMENT DOES NOT TRIGGER 4-PERIOD BEAT RULE ---
        other_intern_res = self.client.post(
            "/api/hr/interns/",
            {
                "full_name": "Meera Krishnan",
                "email": "meera.k@datguc.local",
                "phone": "+91 9847333444",
                "course_name": "HR Analytics Track",
                "course_code": "HRA01",
                "department": "HR Analytics",
                "source": "Direct DatGUC",
                "start_date": "2027-01-01",
                "duration": "2 Months",
                "status": "Active",
            },
            format="json",
        )
        self.assertEqual(other_intern_res.status_code, 201)
        self.assertEqual(other_intern_res.data["department"], "HR Analytics")
        self.assertEqual(other_intern_res.data["source"], "Direct DatGUC")
        self.assertEqual(len(other_intern_res.data["internship_periods"]), 2)

    def test_phase0_foundation_models_seed_and_invariants_smoke(self):
        from django.core.management import call_command
        from .models import (
            Department, SourceOption, InternshipStructure, InternProfile,
            Internship, InternshipPeriod, MentorAssignment, Project,
            ProjectDurationUnit, ProjectAssignment, Submission, Evaluation,
            ExtensionRequest, Presentation, MentorNote, CertificateRequest,
            Certificate, CertificateTemplate, Notification, EmailLog,
            ActivityLog, AttendanceRecord, SiteSetting
        )

        # 1. Run Phase 0 seed_data command (idempotent)
        call_command("seed_data")
        call_command("seed_data")

        # 2. Verify one user per role + 6 canonical departments + source options + structure rows
        for role_code in [UserRole.ADMIN, UserRole.HR, UserRole.MENTOR, UserRole.INTERN]:
            self.assertTrue(User.objects.filter(role=role_code).exists())

        canonical_depts = {
            "HR Analytics", "Data Analytics", "Data Science",
            "Financial Analytics", "Healthcare Analytics", "Other"
        }
        seeded_depts = set(Department.objects.values_list("name", flat=True))
        self.assertTrue(canonical_depts.issubset(seeded_depts))

        seeded_sources = set(SourceOption.objects.values_list("name", flat=True))
        self.assertIn("Direct DatGUC", seeded_sources)
        self.assertIn("BEAT", seeded_sources)

        self.assertGreaterEqual(InternshipStructure.objects.count(), 6)
        self.assertTrue(SiteSetting.objects.filter(key="site_logo").exists())
        self.assertTrue(CertificateTemplate.objects.exists())

        # 3. Verify Rule 1 & Rule 2: Project(duration_value, duration_unit) vs ProjectAssignment & append-only Submissions
        proj = Project.objects.create(
            created_by=self.mentor,
            title="Phase 0 Smoke Project",
            department="Data Analytics",
            duration_value=1,
            duration_unit=ProjectDurationUnit.MONTHS,
            instructions="Verify Phase 0 entity invariants.",
            tools_used=["Python", "SQL"],
        )
        self.assertEqual(proj.duration_value, 1)
        self.assertEqual(proj.duration_unit, "MONTHS")

        assign = ProjectAssignment.objects.create(
            project=proj,
            intern=self.intern,
            mentor=self.mentor,
            assigned_date=timezone.now().date(),
            due_date=timezone.now().date() + timedelta(days=30),
        )
        sub1 = Submission.objects.create(
            assignment=assign,
            submitted_by=self.intern,
            submission_notes="First submission v1",
        )
        sub2 = Submission.objects.create(
            assignment=assign,
            submitted_by=self.intern,
            submission_notes="Second submission v2 (append-only)",
        )
        self.assertEqual(sub1.version, 1)
        self.assertEqual(sub2.version, 2)
        self.assertEqual(Submission.objects.filter(assignment=assign).count(), 2)

        eval_rec = Evaluation.objects.create(
            assignment=assign,
            submission=sub2,
            evaluated_by=self.mentor,
            score=96.0,
            feedback="Verified append-only submission v2",
            decision=Evaluation.EvaluationDecision.COMPLETED,
        )
        self.assertEqual(float(eval_rec.score), 96.0)

        # 4. Verify Rule 3, Rule 4, Rule 5: Internship owns start/end dates; CertificateRequest unique per Internship
        internship, _ = Internship.objects.get_or_create(
            intern=self.intern,
            defaults={
                "mentor": self.mentor,
                "department": "Data Analytics",
                "source": "BEAT",
                "start_date": timezone.now().date(),
                "end_date": timezone.now().date() + timedelta(days=120),
                "duration_months": 4,
            }
        )
        cert_req, created = CertificateRequest.objects.get_or_create(
            internship=internship,
            defaults={
                "intern": self.intern,
                "requested_by_mentor": self.mentor,
            }
        )
        self.assertEqual(cert_req.status, "PENDING")

        # 5. Verify Rule 6, Rule 7, Rule 8: Dated MentorNote, ActivityLog, and de-duplicated EmailLog
        note1 = MentorNote.objects.create(intern=self.intern, mentor=self.mentor, content="Dated observation 1")
        note2 = MentorNote.objects.create(intern=self.intern, mentor=self.mentor, content="Dated observation 2")
        self.assertNotEqual(note1.id, note2.id)

        act = ActivityLog.objects.create(
            actor=self.admin,
            action="PHASE0_SMOKE_VERIFIED",
            entity_type="Internship",
            entity_id=str(internship.id),
            metadata={"verified": True},
        )
        self.assertEqual(act.actor_role, UserRole.ADMIN)

        email_log = EmailLog.objects.create(
            event_id=f"smoke:internship:{internship.id}",
            recipient_user=self.intern,
            recipient_email=self.intern.email,
            subject="Phase 0 Smoke Test Notification",
            body="De-duplicated event delivery check.",
        )
        self.assertEqual(email_log.status, "SENT")

    def test_phase1_auth_rbac_and_admin_governance_module(self):
        from .models import ActivityLog, MentorAssignment, CertificateTemplate

        # 1. Server-side RBAC enforcement: Non-Admin roles receive 403 on all /api/admin/* endpoints (Rule 9)
        for non_admin in [self.hr, self.mentor, self.intern]:
            self.client.force_authenticate(user=non_admin)
            self.assertEqual(self.client.get("/api/admin/dashboard/").status_code, 403)
            self.assertEqual(self.client.get("/api/admin/staff/").status_code, 403)
            self.assertEqual(self.client.get("/api/admin/grants/").status_code, 403)
            self.assertEqual(self.client.get("/api/admin/template/").status_code, 403)
            self.assertEqual(self.client.get("/api/admin/logs/").status_code, 403)

        # 2. ADM-01: Admin Dashboard KPIs & Status Breakdown
        self.client.force_authenticate(user=self.admin)
        dash_res = self.client.get("/api/admin/dashboard/")
        self.assertEqual(dash_res.status_code, 200)
        self.assertIn("kpis", dash_res.data)
        self.assertGreaterEqual(dash_res.data["kpis"]["total_hr"], 1)
        self.assertGreaterEqual(dash_res.data["kpis"]["total_mentors"], 1)
        self.assertEqual(len(dash_res.data["status_breakdown"]), 5)

        # 3. ADM-02: Admin creates HR & Mentor accounts, toggles active status, and verifies first-login password flag
        create_staff = self.client.post(
            "/api/admin/staff/",
            {
                "role": "MENTOR",
                "name": "Noah Mentor",
                "email": "noah.mentor@portal.example.com",
                "phone": "+91 90000 00002",
            },
            format="json",
        )
        self.assertEqual(create_staff.status_code, 201)
        self.assertIn("temp_password", create_staff.data)
        self.assertTrue(create_staff.data["must_change_password"])
        noah_id = create_staff.data["id"]

        # ADM-03: Admin cannot create INTERN accounts via /api/admin/staff/ OR /api/hr/interns/
        bad_role = self.client.post(
            "/api/admin/staff/",
            {"role": "INTERN", "name": "Invalid Intern", "email": "bad@test.local"},
            format="json",
        )
        self.assertEqual(bad_role.status_code, 400)

        admin_create_intern = self.client.post(
            "/api/hr/interns/",
            {
                "full_name": "Admin Blocked Intern",
                "email": "admin.blocked.intern@test.local",
                "course_name": "Data Analytics",
                "course_code": "DA01",
            },
            format="json",
        )
        self.assertEqual(admin_create_intern.status_code, 403)

        # Deactivate Noah Mentor -> login blocked with 403
        deact_staff = self.client.patch(
            "/api/admin/staff/",
            {"id": noah_id, "is_active": False},
            format="json",
        )
        self.assertEqual(deact_staff.status_code, 200)
        self.assertFalse(deact_staff.data["is_active"])

        self.client.force_authenticate(user=None)
        blocked_noah = self.client.post(
            "/api/auth/login/",
            {"username": "noah.mentor@portal.example.com", "password": create_staff.data["temp_password"]},
            format="json",
        )
        self.assertEqual(blocked_noah.status_code, 403)

        # Reactivate Noah Mentor and verify forced password change on first login
        self.client.force_authenticate(user=self.admin)
        self.client.patch("/api/admin/staff/", {"id": noah_id, "is_active": True}, format="json")

        self.client.force_authenticate(user=None)
        noah_login = self.client.post(
            "/api/auth/login/",
            {"username": "noah.mentor@portal.example.com", "password": create_staff.data["temp_password"]},
            format="json",
        )
        self.assertEqual(noah_login.status_code, 200)
        self.assertTrue(noah_login.data["must_change_password"])

        noah_user = User.objects.get(id=noah_id)
        self.client.force_authenticate(user=noah_user)
        noah_pwd_change = self.client.post(
            "/api/auth/change-password/",
            {
                "current_password": create_staff.data["temp_password"],
                "new_password": "NoahPermanent#2026",
                "confirm_password": "NoahPermanent#2026",
            },
            format="json",
        )
        self.assertEqual(noah_pwd_change.status_code, 200)
        self.assertFalse(noah_pwd_change.data["must_change_password"])

        # Login Rate Limiting (5 failed attempts -> 429 Too Many Requests)
        self.client.force_authenticate(user=None)
        for _ in range(5):
            fail_login = self.client.post(
                "/api/auth/login/",
                {"username": "noah.mentor@portal.example.com", "password": "wrong-password"},
                format="json",
            )
            self.assertEqual(fail_login.status_code, 401)
        rate_limited = self.client.post(
            "/api/auth/login/",
            {"username": "noah.mentor@portal.example.com", "password": "wrong-password"},
            format="json",
        )
        self.assertEqual(rate_limited.status_code, 429)

        # 4. ADM-04: Cross-Mentor Access Grants (create, list, revoke)
        self.client.force_authenticate(user=self.admin)
        grant_create = self.client.post(
            "/api/admin/grants/",
            {
                "owner_id": self.mentor.id,
                "grantee_id": noah_id,
                "owner_name": "David Mentor",
                "grantee_name": "Noah Mentor",
            },
            format="json",
        )
        self.assertEqual(grant_create.status_code, 201)
        grant_id = grant_create.data["id"]

        grants_list = self.client.get("/api/admin/grants/")
        self.assertEqual(grants_list.status_code, 200)
        self.assertTrue(any(g["id"] == grant_id for g in grants_list.data))

        grant_revoke = self.client.delete("/api/admin/grants/", {"id": grant_id}, format="json")
        self.assertEqual(grant_revoke.status_code, 200)
        self.assertFalse(MentorAssignment.objects.get(id=grant_id).active)

        # 5. ADM-08: Admin-Managed Lists (Departments and Source Options)
        dept_create = self.client.post(
            "/api/admin/departments/",
            {
                "name": "Supply Chain Analytics",
                "code": "SCA",
                "description": "Operations and logistics analytics",
                "is_active": True,
            },
            format="json",
        )
        self.assertEqual(dept_create.status_code, 201)

        src_create = self.client.post(
            "/api/admin/sources/",
            {
                "name": "Corporate Partner",
                "code": "CORP_PARTNER",
                "description": "Enterprise sponsored intake",
                "is_active": True,
            },
            format="json",
        )
        self.assertEqual(src_create.status_code, 201)

        # Non-Admin can read lists but cannot mutate /api/admin/departments/ or /api/admin/sources/
        self.client.force_authenticate(user=self.hr)
        self.assertEqual(self.client.get("/api/admin/sources/").status_code, 200)
        self.assertEqual(
            self.client.post("/api/admin/sources/", {"name": "Blocked", "code": "BLK"}, format="json").status_code,
            403,
        )

        # 6. Certificate Template Configuration
        self.client.force_authenticate(user=self.admin)
        tpl_update = self.client.put(
            "/api/admin/template/",
            {
                "organisation": "Beat Global Analytics",
                "programTitle": "Enterprise Data Analytics Cohort",
                "bodyText": "has completed the 4-Month Data Analytics Internship",
                "signatoryName": "Dr. A. Sharma",
                "signatoryTitle": "Chief Academic Officer",
                "accentColor": "#2563EB",
            },
            format="json",
        )
        self.assertEqual(tpl_update.status_code, 200)
        self.assertEqual(tpl_update.data["organisation"], "Beat Global Analytics")
        self.assertEqual(CertificateTemplate.objects.first().signatory_name, "Dr. A. Sharma")

        # 7. ADM-11 & Rule 7: Verify ActivityLog records & server-side filters (?action=, ?role=, ?q=)
        logs_res = self.client.get("/api/admin/logs/")
        self.assertEqual(logs_res.status_code, 200)
        logged_actions = {entry["action"] for entry in logs_res.data}
        self.assertIn("USER_CREATED", logged_actions)
        self.assertIn("STAFF_ACCOUNT_UPDATED", logged_actions)
        self.assertIn("CROSS_MENTOR_GRANT_CREATED", logged_actions)
        self.assertIn("CROSS_MENTOR_GRANT_REVOKED", logged_actions)
        self.assertIn("DEPARTMENT_CREATED", logged_actions)
        self.assertIn("SOURCE_OPTION_CREATED", logged_actions)
        self.assertIn("CERTIFICATE_TEMPLATE_UPDATED", logged_actions)

        filtered_logs = self.client.get("/api/admin/logs/?action=SOURCE_OPTION_CREATED&role=ADMIN")
        self.assertEqual(filtered_logs.status_code, 200)
        self.assertEqual(len(filtered_logs.data), 1)
        self.assertEqual(filtered_logs.data[0]["action"], "SOURCE_OPTION_CREATED")

    def test_phase2_hr_intern_registration_allocation_and_mentor_reassignment(self):
        from datetime import datetime
        from .models import (
            EmailLog, Notification, ActivityLog, InternshipPeriod,
            InternProfile, Internship, MentorAssignment
        )
        from .intern_import_service import calculate_calendar_month_periods

        self.client.force_authenticate(user=self.hr)

        # 1. HR-10 to HR-13 & HR-14 to HR-19: Register Intern with Phone 1, Phone 2, Address,
        # Educational Qualification, Department=Data Analytics, Source=BEAT -> 4 consecutive 1-month periods
        reg_res = self.client.post(
            "/api/hr/interns/",
            {
                "full_name": "Kiran George",
                "phone": "+91 9847010101",
                "phone2": "+91 9847010102",
                "email": "kiran.george@beat.local",
                "address": "42 Marine Drive, Kochi, Kerala",
                "education_qualification": "M.Sc. Data Analytics",
                "course_name": "M.Sc. Data Analytics",
                "course_code": "DA01",
                "department": "Data Analytics",
                "source": "BEAT",
                "start_date": "2028-01-31",  # Leap year month-end edge case!
            },
            format="json",
        )
        self.assertEqual(reg_res.status_code, 201)
        kiran_id = reg_res.data["id"]
        self.assertEqual(reg_res.data["phone"], "+91 9847010101")
        self.assertEqual(reg_res.data["phone2"], "+91 9847010102")
        self.assertEqual(reg_res.data["address"], "42 Marine Drive, Kochi, Kerala")
        self.assertEqual(reg_res.data["education_qualification"], "M.Sc. Data Analytics")
        self.assertEqual(reg_res.data["department"], "Data Analytics")
        self.assertEqual(reg_res.data["source"], "BEAT")
        self.assertEqual(reg_res.data["duration"], "4 Months")
        self.assertTrue(reg_res.data["must_change_password"])

        # Verify welcome EmailLog and Notification were created and de-duplicated
        self.assertTrue(EmailLog.objects.filter(recipient_email="kiran.george@beat.local").exists())
        self.assertTrue(Notification.objects.filter(recipient_id=kiran_id, notification_type="REGISTRATION").exists())

        # Verify InternProfile and Internship rows were automatically created
        self.assertTrue(InternProfile.objects.filter(user_id=kiran_id, phone2="+91 9847010102").exists())
        self.assertTrue(Internship.objects.filter(intern_id=kiran_id, duration_months=4).exists())

        # Verify 4 consecutive 1-month periods on leap-year month-end (2028-01-31 -> 2028-02-29 etc.) with zero gaps/overlaps
        periods = reg_res.data["internship_periods"]
        self.assertEqual(len(periods), 4)
        for idx in range(len(periods) - 1):
            curr_end = datetime.strptime(str(periods[idx]["end_date"]), "%Y-%m-%d").date()
            next_start = datetime.strptime(str(periods[idx + 1]["start_date"]), "%Y-%m-%d").date()
            self.assertEqual(next_start - curr_end, timedelta(days=1))

        # 2. Duplicate Email Validation -> rejected with 400
        dup_email_res = self.client.post(
            "/api/hr/interns/",
            {
                "full_name": "Duplicate Email Intern",
                "phone": "+91 9847099999",
                "email": "kiran.george@beat.local",
                "course_name": "Data Analytics",
                "course_code": "DA01",
                "department": "Data Analytics",
                "source": "BEAT",
            },
            format="json",
        )
        self.assertEqual(dup_email_res.status_code, 400)
        self.assertIn("email", dup_email_res.data)

        # 3. HR-18: Editing department/source regenerates periods ONLY if none has started
        edit_before_start = self.client.patch(
            f"/api/hr/interns/{kiran_id}/",
            {"department": "Other", "source": "Direct DatGUC", "duration": "1 Month"},
            format="json",
        )
        self.assertEqual(edit_before_start.status_code, 200)
        self.assertEqual(len(edit_before_start.data["internship_periods"]), 1)

        # Switch back to Data Analytics + BEAT while Period 1 is still 'Not Started' -> regenerates 4 periods
        regen_4 = self.client.patch(
            f"/api/hr/interns/{kiran_id}/",
            {"department": "Data Analytics", "source": "BEAT"},
            format="json",
        )
        self.assertEqual(regen_4.status_code, 200)
        self.assertEqual(len(regen_4.data["internship_periods"]), 4)

        # Start Period 1 ('Ongoing'), then attempt to change Department/Source -> BLOCKED with 400 and clear message!
        p1_id = regen_4.data["internship_periods"][0]["id"]
        self.client.patch(f"/api/internship-periods/{p1_id}/", {"status": "Ongoing"}, format="json")

        blocked_regen = self.client.patch(
            f"/api/hr/interns/{kiran_id}/",
            {"department": "HR Analytics", "source": "Direct DatGUC"},
            format="json",
        )
        self.assertEqual(blocked_regen.status_code, 400)
        self.assertIn("already started", str(blocked_regen.data))

        # 4. HR-20: Search, Filter by Department/Source, and Sort on /api/hr/interns/
        list_filtered = self.client.get("/api/hr/interns/?department=Data Analytics&source=BEAT&ordering=name")
        self.assertEqual(list_filtered.status_code, 200)
        self.assertTrue(any(i["id"] == kiran_id for i in list_filtered.data))

        # 5. HR-21 to HR-23: Assign and Reassign Mentors with auto-updated assigned_intern_count & ActivityLog
        mentor2 = User.objects.create_user(
            username="mentor_two",
            email="mentor2@test.local",
            password="pass",
            first_name="Second",
            last_name="Mentor",
            role=UserRole.MENTOR,
        )
        initial_m1_count = self.mentor.assigned_intern_count

        assign_m1 = self.client.post(
            f"/api/hr/interns/{kiran_id}/assign-mentor/",
            {"mentor_id": self.mentor.id},
            format="json",
        )
        self.assertEqual(assign_m1.status_code, 200)
        self.assertEqual(assign_m1.data["assigned_mentor"], self.mentor.id)
        self.assertEqual(self.mentor.assigned_intern_count, initial_m1_count + 1)

        # Reassign to mentor2 -> mentor1 count decreases, mentor2 count increases, ActivityLog records MENTOR_REASSIGNED
        reassign_m2 = self.client.post(
            f"/api/hr/interns/{kiran_id}/assign-mentor/",
            {"mentor_id": mentor2.id},
            format="json",
        )
        self.assertEqual(reassign_m2.status_code, 200)
        self.assertEqual(reassign_m2.data["assigned_mentor"], mentor2.id)
        self.assertEqual(self.mentor.assigned_intern_count, initial_m1_count)
        self.assertEqual(mentor2.assigned_intern_count, 1)

        actions_logged = set(ActivityLog.objects.values_list("action", flat=True))
        self.assertIn("INTERN_CREATED", actions_logged)
        self.assertIn("MENTOR_ASSIGNED", actions_logged)
        self.assertIn("MENTOR_REASSIGNED", actions_logged)

    def test_phase3_mentor_projects_ownership_multi_assign_status_engine_and_due_date_validation(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .models import MentorAssignment, ProjectAssignment, ProjectAssignmentStatus
        from .tasks import send_daily_deadline_reminders
        from .intern_import_service import allocate_internship_periods_for_intern

        mentor2 = User.objects.create_user(
            username="mentor_other",
            email="mentor.other@test.local",
            password="pass",
            first_name="Other",
            last_name="Mentor",
            role=UserRole.MENTOR,
        )
        intern2 = User.objects.create_user(
            username="intern_two",
            email="intern2@test.local",
            password="pass",
            first_name="Second",
            last_name="Intern",
            role=UserRole.INTERN,
            department="Data Analytics",
            source="BEAT",
            start_date=timezone.now().date(),
            assigned_mentor=self.mentor,
        )
        allocate_internship_periods_for_intern(intern2)

        # Ensure self.intern is Data Analytics + BEAT with 4 periods starting 2027-01-01
        self.intern.department = "Data Analytics"
        self.intern.source = "BEAT"
        self.intern.start_date = timezone.datetime(2027, 1, 1).date()
        self.intern.save()
        periods = allocate_internship_periods_for_intern(self.intern, regenerate=True)
        self.assertEqual(len(periods), 4)
        period1 = periods[0]  # 2027-01-01 -> 2027-01-31

        # 1. Reusable Project creation with duration_value + duration_unit, multi-select tools, and PDF-only validation
        self.client.force_authenticate(user=self.mentor)
        bad_pdf = SimpleUploadedFile("instructions.exe", b"not-a-pdf", content_type="application/octet-stream")
        bad_proj_res = self.client.post(
            "/api/mentor/projects/",
            {
                "title": "Invalid Instruction File Project",
                "duration_value": 1,
                "duration_unit": "MONTHS",
                "instructions": "Should fail PDF check",
                "instruction_pdf": bad_pdf,
            },
            format="multipart",
        )
        self.assertEqual(bad_proj_res.status_code, 400)

        proj1_res = self.client.post(
            "/api/mentor/projects/",
            {
                "title": "SQL & Power BI Executive Revenue Scorecard",
                "department": "Data Analytics",
                "duration_value": 2,
                "duration_unit": "WEEKS",
                "tools_used": ["Excel", "SQL", "Power BI", "Python"],
                "instructions": "Build executive KPI scorecard.",
                "data_source_type": "DATABASE",
                "data_source_description": "postgres://analytics_db/revenue",
            },
            format="json",
        )
        self.assertEqual(proj1_res.status_code, 201)
        self.assertEqual(proj1_res.data["duration_value"], 2)
        self.assertEqual(proj1_res.data["duration_unit"], "WEEKS")
        self.assertEqual(proj1_res.data["project_duration"], "2 Weeks")
        proj1_id = proj1_res.data["id"]

        proj2_res = self.client.post(
            "/api/mentor/projects/",
            {
                "title": "1-Month Cohort Churn Modeling",
                "department": "Data Analytics",
                "duration_value": 1,
                "duration_unit": "MONTHS",
                "tools_used": ["Python", "SQL", "Tableau"],
                "instructions": "Build 1-month churn model.",
                "data_source_type": "API",
                "data_source_description": "https://api.internal/churn",
            },
            format="json",
        )
        self.assertEqual(proj2_res.status_code, 201)
        proj2_id = proj2_res.data["id"]

        # 2. Ownership permissions: Mentor2 cannot edit or delete Mentor1's project
        self.client.force_authenticate(user=mentor2)
        edit_other = self.client.patch(
            f"/api/mentor/projects/{proj1_id}/",
            {"title": "Unauthorized Edit"},
            format="json",
        )
        self.assertEqual(edit_other.status_code, 403)
        del_other = self.client.delete(f"/api/mentor/projects/{proj1_id}/")
        self.assertEqual(del_other.status_code, 403)

        # Mentor1 CAN edit their own project
        self.client.force_authenticate(user=self.mentor)
        edit_own = self.client.patch(
            f"/api/mentor/projects/{proj1_id}/",
            {"title": "SQL & Power BI Executive Scorecard v2"},
            format="json",
        )
        self.assertEqual(edit_own.status_code, 200)

        # 3. "My Interns" list scoped to mentor + Admin-authorised cross-mentor exception + MEN-11 & MEN-12 4-period profile
        self.client.force_authenticate(user=mentor2)
        m2_interns_before = self.client.get("/api/mentor/interns/")
        self.assertEqual(len(m2_interns_before.data), 0)
        self.assertEqual(self.client.get(f"/api/mentor/interns/{self.intern.id}/").status_code, 403)

        # Admin grants mentor2 cross-mentor access to self.mentor's interns
        MentorAssignment.objects.create(
            mentor=mentor2,
            owner_mentor=self.mentor,
            assigned_by=self.admin,
            is_primary=False,
            is_cross_mentor_grant=True,
            active=True,
        )
        m2_interns_after = self.client.get("/api/mentor/interns/")
        self.assertGreaterEqual(len(m2_interns_after.data), 2)

        profile_res = self.client.get(f"/api/mentor/interns/{self.intern.id}/")
        self.assertEqual(profile_res.status_code, 200)
        self.assertEqual(len(profile_res.data["periods"]), 4)
        self.assertEqual(profile_res.data["intern"]["department"], "Data Analytics")
        self.assertEqual(profile_res.data["intern"]["source"], "BEAT")

        # 4. MEN-16: Assign project to intern with default due_date = assigned_date + duration,
        # validate against internship period boundaries, and support multi-assign
        self.client.force_authenticate(user=self.mentor)

        # Out-of-bounds due_date for Period 1 (2027-01-01 .. 2027-01-31) -> rejected with 400
        out_of_bounds = self.client.post(
            "/api/mentor/assignments/",
            {
                "project": proj2_id,
                "intern": self.intern.id,
                "internship_period": period1.id,
                "assigned_date": "2027-01-01",
                "due_date": "2027-02-15",  # Exceeds Period 1 end_date (2027-01-31)
            },
            format="json",
        )
        self.assertEqual(out_of_bounds.status_code, 400)
        self.assertIn("MEN-16", str(out_of_bounds.data))

        # Valid assignment with omitted due_date -> defaults to assigned_date (2027-01-01) + 1 Month = 2027-01-31
        assign1_res = self.client.post(
            "/api/mentor/assignments/",
            {
                "project": proj2_id,
                "intern": self.intern.id,
                "internship_period": period1.id,
                "assigned_date": "2027-01-01",
            },
            format="json",
        )
        self.assertEqual(assign1_res.status_code, 201)
        self.assertEqual(str(assign1_res.data["due_date"]), "2027-01-31")
        assign1_id = assign1_res.data["id"]

        # Multi-assign: Same project (proj2) to another intern (intern2), and second project (proj1) to same intern (self.intern)
        assign_same_proj_other_intern = self.client.post(
            "/api/mentor/assignments/",
            {
                "project": proj2_id,
                "intern": intern2.id,
                "assigned_date": "2027-01-01",
            },
            format="json",
        )
        self.assertEqual(assign_same_proj_other_intern.status_code, 201)

        assign_second_proj_same_intern = self.client.post(
            "/api/mentor/assignments/",
            {
                "project": proj1_id,
                "intern": self.intern.id,
                "assigned_date": "2027-01-05",
            },
            format="json",
        )
        self.assertEqual(assign_second_proj_same_intern.status_code, 201)
        # Default due_date for 2 WEEKS project from 2027-01-05 = 2027-01-19
        self.assertEqual(str(assign_second_proj_same_intern.data["due_date"]), "2027-01-19")

        # 5. Status Engine: Valid transitions succeed; invalid jump (ASSIGNED -> COMPLETED directly) rejected with 400
        invalid_jump = self.client.post(
            f"/api/mentor/assignments/{assign1_id}/transition-status/",
            {"status": "COMPLETED"},
            format="json",
        )
        self.assertEqual(invalid_jump.status_code, 400)

        # Valid sequence: ASSIGNED -> IN_PROGRESS -> SUBMITTED -> UNDER_REVIEW -> REVISION_REQUIRED -> RESUBMITTED -> COMPLETED
        for next_st in [
            "IN_PROGRESS",
            "SUBMITTED",
            "UNDER_REVIEW",
            "REVISION_REQUIRED",
            "RESUBMITTED",
            "COMPLETED",
        ]:
            step_res = self.client.post(
                f"/api/mentor/assignments/{assign1_id}/transition-status/",
                {"status": next_st},
                format="json",
            )
            self.assertEqual(step_res.status_code, 200)
            self.assertEqual(step_res.data["status"], next_st)

        # Scheduled job marks past-due active assignments OVERDUE
        past_assign = ProjectAssignment.objects.create(
            project_id=proj1_id,
            intern=self.intern,
            mentor=self.mentor,
            assigned_date=timezone.now().date() - timedelta(days=20),
            due_date=timezone.now().date() - timedelta(days=2),
            status=ProjectAssignmentStatus.IN_PROGRESS,
        )
        send_daily_deadline_reminders()
        past_assign.refresh_from_db()
        self.assertEqual(past_assign.status, ProjectAssignmentStatus.OVERDUE)

    def test_phase4_intern_mentor_delivery_workflow_append_only_submissions_extensions_presentations_and_notes(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .models import (
            Project, ProjectAssignment, Submission, Evaluation,
            ExtensionRequest, PresentationSchedule, MentorNote, ActivityLog
        )

        other_intern = User.objects.create_user(
            username="other_intern_p4",
            email="other.p4@test.local",
            password="pass",
            first_name="Other",
            last_name="Intern",
            role=UserRole.INTERN,
            department="Data Analytics",
            source="BEAT",
            assigned_mentor=self.mentor,
        )

        proj = Project.objects.create(
            created_by=self.mentor,
            title="Phase 4 Delivery Pipeline Project",
            department="Data Analytics",
            duration_value=1,
            duration_unit="MONTHS",
            instructions="Deliver ETL and BI workbook.",
            tools_used=["Python", "SQL"],
        )
        assign = ProjectAssignment.objects.create(
            project=proj,
            intern=self.intern,
            mentor=self.mentor,
            assigned_date=timezone.now().date(),
            due_date=timezone.now().date() + timedelta(days=15),
        )
        other_assign = ProjectAssignment.objects.create(
            project=proj,
            intern=other_intern,
            mentor=self.mentor,
            assigned_date=timezone.now().date(),
            due_date=timezone.now().date() + timedelta(days=15),
        )

        # 1. Intern submits v1 -> status becomes SUBMITTED, Submission v1 created
        self.client.force_authenticate(user=self.intern)
        f1 = SimpleUploadedFile("solution_v1.zip", b"zip-bytes-v1", content_type="application/zip")
        sub1_res = self.client.post(
            f"/api/intern/assignments/{assign.id}/submit/",
            {"submission_file": f1, "submission_notes": "Initial v1 pipeline delivery"},
            format="multipart",
        )
        self.assertEqual(sub1_res.status_code, 200)
        self.assertEqual(sub1_res.data["status"], "SUBMITTED")
        self.assertEqual(len(sub1_res.data["submissions"]), 1)
        self.assertEqual(sub1_res.data["submissions"][0]["version"], 1)

        # 2. Mentor evaluates v1: score bounds check (-5 and 105 rejected with 400), then requests revision (score 72)
        self.client.force_authenticate(user=self.mentor)
        self.assertEqual(
            self.client.post(
                f"/api/mentor/assignments/{assign.id}/evaluate/",
                {"score": 105, "evaluation_notes": "Too high"},
                format="json",
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.post(
                f"/api/mentor/assignments/{assign.id}/evaluate/",
                {"score": -5, "evaluation_notes": "Negative"},
                format="json",
            ).status_code,
            400,
        )

        rev_eval = self.client.post(
            f"/api/mentor/assignments/{assign.id}/evaluate/",
            {
                "score": 72.0,
                "evaluation_notes": "Please add cohort retention SQL indexes and resubmit.",
                "mark_completed": False,
                "request_revision": True,
            },
            format="json",
        )
        self.assertEqual(rev_eval.status_code, 200)
        self.assertEqual(rev_eval.data["status"], "REVISION_REQUIRED")
        self.assertEqual(len(rev_eval.data["evaluations"]), 1)

        # 3. Rule 2: Intern resubmits v2 -> status becomes RESUBMITTED; v1 is NEVER overwritten (both v1 and v2 exist)
        self.client.force_authenticate(user=self.intern)
        f2 = SimpleUploadedFile("solution_v2.zip", b"zip-bytes-v2", content_type="application/zip")
        sub2_res = self.client.post(
            f"/api/intern/assignments/{assign.id}/submit/",
            {"submission_file": f2, "submission_notes": "Revised v2 with cohort SQL indexes"},
            format="multipart",
        )
        self.assertEqual(sub2_res.status_code, 200)
        self.assertEqual(sub2_res.data["status"], "RESUBMITTED")
        self.assertEqual(len(sub2_res.data["submissions"]), 2)
        versions = sorted([s["version"] for s in sub2_res.data["submissions"]])
        self.assertEqual(versions, [1, 2])
        notes_history = {s["version"]: s["submission_notes"] for s in sub2_res.data["submissions"]}
        self.assertEqual(notes_history[1], "Initial v1 pipeline delivery")
        self.assertEqual(notes_history[2], "Revised v2 with cohort SQL indexes")

        # 4. Mentor approves v2 (score 96, mark_completed=True) -> both Evaluations preserved in history
        self.client.force_authenticate(user=self.mentor)
        comp_eval = self.client.post(
            f"/api/mentor/assignments/{assign.id}/evaluate/",
            {
                "score": 96.5,
                "evaluation_notes": "All SQL indexes and cohort charts verified. Approved!",
                "mark_completed": True,
                "request_revision": False,
            },
            format="json",
        )
        self.assertEqual(comp_eval.status_code, 200)
        self.assertEqual(comp_eval.data["status"], "COMPLETED")
        self.assertEqual(len(comp_eval.data["evaluations"]), 2)

        # 5. Extension request: Intern requests extension -> Mentor approves with revised due_date -> assignment.due_date updates
        self.client.force_authenticate(user=self.intern)
        new_due_str = str(timezone.now().date() + timedelta(days=25))
        ext_create = self.client.post(
            "/api/intern/extensions/",
            {
                "assignment": assign.id,
                "reason": "Need 10 extra days for live data backfill.",
                "requested_date": new_due_str,
            },
            format="json",
        )
        self.assertEqual(ext_create.status_code, 201)
        self.assertEqual(ext_create.data["status"], "PENDING")
        ext_id = ext_create.data["id"]

        self.client.force_authenticate(user=self.mentor)
        ext_approve = self.client.post(
            f"/api/mentor/extensions/{ext_id}/respond/",
            {
                "status": "APPROVED",
                "mentor_notes": "Approved for live data backfill.",
                "revised_due_date": new_due_str,
            },
            format="json",
        )
        self.assertEqual(ext_approve.status_code, 200)
        self.assertEqual(ext_approve.data["status"], "APPROVED")
        assign.refresh_from_db()
        self.assertEqual(str(assign.due_date), new_due_str)

        # 6. Presentations: Mentor schedules, reschedules, and cancels -> Intern sees updates automatically
        pres_create = self.client.post(
            "/api/mentor/presentations/",
            {
                "project": proj.id,
                "assignment": assign.id,
                "intern": self.intern.id,
                "presentation_date": str(timezone.now().date() + timedelta(days=3)),
                "presentation_time": "15:00:00",
                "google_meet_link": "https://meet.google.com/phase4-demo",
                "status": "SCHEDULED",
                "notes": "Initial walkthrough",
            },
            format="json",
        )
        self.assertEqual(pres_create.status_code, 201)
        pres_id = pres_create.data["id"]

        pres_resched = self.client.patch(
            f"/api/mentor/presentations/{pres_id}/",
            {"status": "RESCHEDULED", "presentation_time": "16:30:00"},
            format="json",
        )
        self.assertEqual(pres_resched.status_code, 200)
        self.assertEqual(pres_resched.data["status"], "RESCHEDULED")

        pres_cancel = self.client.patch(
            f"/api/mentor/presentations/{pres_id}/",
            {"status": "CANCELLED"},
            format="json",
        )
        self.assertEqual(pres_cancel.status_code, 200)
        self.assertEqual(pres_cancel.data["status"], "CANCELLED")

        # 7. Rule 6: Mentor adds two individual dated MentorNote records -> both preserved & shown to Intern
        note_a = self.client.post(
            f"/api/mentor/interns/{self.intern.id}/notes/",
            {"content": "Week 1 check-in: SQL schema looks clean.", "note_date": "2027-01-10"},
            format="json",
        )
        self.assertEqual(note_a.status_code, 201)
        note_b = self.client.post(
            f"/api/mentor/interns/{self.intern.id}/notes/",
            {"content": "Week 2 check-in: Retention chart completed.", "note_date": "2027-01-17"},
            format="json",
        )
        self.assertEqual(note_b.status_code, 201)
        self.assertNotEqual(note_a.data["id"], note_b.data["id"])

        # 8. Intern data isolation: self.intern only sees their own assignments, extensions, presentations, and notes
        self.client.force_authenticate(user=self.intern)
        intern_assign_list = self.client.get("/api/intern/assignments/")
        self.assertEqual(intern_assign_list.status_code, 200)
        returned_assign_ids = {a["id"] for a in intern_assign_list.data}
        self.assertIn(assign.id, returned_assign_ids)
        self.assertNotIn(other_assign.id, returned_assign_ids)

        # Intern cannot submit or request extension on another intern's assignment (404)
        self.assertEqual(
            self.client.post(
                f"/api/intern/assignments/{other_assign.id}/submit/",
                {"submission_notes": "Unauthorized attempt"},
                format="json",
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                "/api/intern/extensions/",
                {
                    "assignment": other_assign.id,
                    "reason": "Unauthorized extension",
                    "requested_date": new_due_str,
                },
                format="json",
            ).status_code,
            404,
        )

        intern_profile = self.client.get("/api/intern/profile/")
        self.assertEqual(intern_profile.status_code, 200)
        self.assertGreaterEqual(len(intern_profile.data["mentor_notes"]), 2)
        self.assertTrue(any(p["id"] == pres_id and p["status"] == "CANCELLED" for p in intern_profile.data["presentations"]))
        self.assertTrue(any(e["id"] == ext_id and e["status"] == "APPROVED" for e in intern_profile.data["extensions"]))

        # 9. Verify ActivityLog recorded every Phase 4 action
        logged_actions = set(ActivityLog.objects.values_list("action", flat=True))
        for expected_action in [
            "PROJECT_SUBMITTED",
            "ASSIGNMENT_REVISION_REQUESTED",
            "PROJECT_RESUBMITTED",
            "ASSIGNMENT_EVALUATED_COMPLETED",
            "EXTENSION_REQUESTED",
            "EXTENSION_REQUEST_APPROVED",
            "PRESENTATION_SCHEDULED",
            "PRESENTATION_RESCHEDULED",
            "PRESENTATION_CANCELLED",
            "MENTOR_NOTE_ADDED",
        ]:
            self.assertIn(expected_action, logged_actions)

    def test_phase5_internship_completion_per_period_certificates_template_pdf_and_duplicate_prevention(self):
        from .models import (
            InternshipPeriod, CertificateRequest, CertificateTemplate,
            EmailLog, ActivityLog
        )

        # 1. HR registers a BEAT Data Analytics intern (auto-generates 4 consecutive 1-month periods)
        self.client.force_authenticate(user=self.hr)
        beat_res = self.client.post(
            "/api/hr/interns/",
            {
                "full_name": "Rohan Menon",
                "email": "rohan.menon.phase5@test.local",
                "phone": "+91 9845001122",
                "address": "Bengaluru, KA",
                "education_qualification": "B.Tech Computer Science",
                "department": "Data Analytics",
                "source": "BEAT",
                "start_date": "2027-01-01",
                "assigned_mentor": self.mentor.id,
            },
            format="json",
        )
        self.assertEqual(beat_res.status_code, 201)
        beat_intern = User.objects.get(id=beat_res.data["id"])
        periods = list(InternshipPeriod.objects.filter(intern=beat_intern).order_by("period_number"))
        self.assertEqual(len(periods), 4)
        p1, p2 = periods[0], periods[1]

        # 2. Rule 3: Completing a project assignment NEVER auto-completes an internship or creates a certificate
        self.client.force_authenticate(user=self.mentor)
        proj = Project.objects.create(
            created_by=self.mentor,
            title="Monthly Cohort Funnel",
            instructions="Analyze funnel dropoffs",
            duration_value=2,
            duration_unit="WEEKS",
        )
        assign = ProjectAssignment.objects.create(
            project=proj,
            intern=beat_intern,
            mentor=self.mentor,
            internship_period=p1,
            assigned_date=p1.start_date,
            due_date=p1.end_date,
            status=ProjectAssignmentStatus.SUBMITTED,
        )
        eval_res = self.client.post(
            f"/api/mentor/assignments/{assign.id}/evaluate/",
            {"score": 95, "evaluation_notes": "Clean analysis", "mark_completed": True},
            format="json",
        )
        self.assertEqual(eval_res.status_code, 200)
        p1.refresh_from_db()
        self.assertNotEqual(p1.status, InternshipPeriod.PeriodStatus.COMPLETED)
        self.assertNotEqual(p1.status, InternshipPeriod.PeriodStatus.CERTIFICATE_PENDING)
        self.assertEqual(Certificate.objects.filter(intern=beat_intern).count(), 0)
        self.assertEqual(CertificateRequest.objects.filter(intern=beat_intern).count(), 0)

        # 3. Intern cannot self-complete internship or self-create a certificate request (403)
        self.client.force_authenticate(user=beat_intern)
        self.assertEqual(self.client.post("/api/intern/certificate/", {}, format="json").status_code, 403)
        self.assertEqual(
            self.client.post(f"/api/mentor/interns/{beat_intern.id}/complete-internship/", {"period_id": p1.id}, format="json").status_code,
            403,
        )
        self.assertEqual(self.client.get("/api/hr/certificates/").status_code, 403)

        # 4. Mentor completes Period 1 and Period 2 separately -> creates 2 distinct Certificate & CertificateRequest rows
        self.client.force_authenticate(user=self.mentor)
        comp_p1 = self.client.post(
            f"/api/mentor/interns/{beat_intern.id}/complete-internship/",
            {"period_id": p1.id},
            format="json",
        )
        self.assertEqual(comp_p1.status_code, 201)
        cert_p1_id = comp_p1.data["id"]
        self.assertEqual(comp_p1.data["internship_period"], p1.id)
        self.assertEqual(comp_p1.data["start_date"], str(p1.start_date))
        self.assertEqual(comp_p1.data["end_date"], str(p1.end_date))
        self.assertEqual(comp_p1.data["completed_by_mentor"], self.mentor.id)

        p1.refresh_from_db()
        self.assertEqual(p1.status, InternshipPeriod.PeriodStatus.CERTIFICATE_PENDING)
        self.assertEqual(p1.completed_by_mentor_id, self.mentor.id)
        self.assertIsNotNone(p1.completion_date)
        self.assertTrue(CertificateRequest.objects.filter(internship_period=p1, status="PENDING").exists())

        # Duplicate prevention: attempting to complete Period 1 again while PENDING returns 400 and creates no duplicate
        dup_p1 = self.client.post(
            f"/api/mentor/interns/{beat_intern.id}/complete-internship/",
            {"period_id": p1.id},
            format="json",
        )
        self.assertEqual(dup_p1.status_code, 400)
        self.assertEqual(Certificate.objects.filter(intern=beat_intern, internship_period=p1).count(), 1)

        # Mentor completes Period 2 via /api/internship-periods/<id>/complete/
        comp_p2 = self.client.post(f"/api/internship-periods/{p2.id}/complete/", {}, format="json")
        self.assertEqual(comp_p2.status_code, 201)
        cert_p2_first_id = comp_p2.data["id"]
        self.assertEqual(comp_p2.data["start_date"], str(p2.start_date))
        self.assertEqual(comp_p2.data["end_date"], str(p2.end_date))

        # 5. HR rejects Period 2 certificate with reason -> period becomes Certificate Rejected and intern is notified
        self.client.force_authenticate(user=self.hr)
        rej_p2 = self.client.post(
            f"/api/hr/certificates/{cert_p2_first_id}/reject/",
            {"reason": "Pending final month-2 presentation recording."},
            format="json",
        )
        self.assertEqual(rej_p2.status_code, 200)
        self.assertEqual(rej_p2.data["status"], "REJECTED")
        self.assertEqual(rej_p2.data["rejection_reason"], "Pending final month-2 presentation recording.")
        p2.refresh_from_db()
        self.assertEqual(p2.status, InternshipPeriod.PeriodStatus.CERTIFICATE_REJECTED)
        self.assertTrue(
            Notification.objects.filter(recipient=beat_intern, title__icontains="Certificate Request Update").exists()
        )
        # Rejected certificate cannot be downloaded (400)
        self.client.force_authenticate(user=beat_intern)
        self.assertEqual(self.client.get(f"/api/certificates/{cert_p2_first_id}/download/").status_code, 400)

        # Mentor re-completes Period 2 after rejection -> succeeds with a new PENDING certificate request
        self.client.force_authenticate(user=self.mentor)
        recomp_p2 = self.client.post(f"/api/internship-periods/{p2.id}/complete/", {}, format="json")
        self.assertEqual(recomp_p2.status_code, 201)
        cert_p2_id = recomp_p2.data["id"]
        self.assertNotEqual(cert_p2_id, cert_p2_first_id)

        # 6. Admin customises CertificateTemplate & verifies Admin can also view certificate records
        self.client.force_authenticate(user=self.admin)
        tpl_res = self.client.put(
            "/api/admin/template/",
            {
                "organisation": "Beat Quantum Academy",
                "programTitle": "Data Analytics Mastery Track",
                "bodyText": "has successfully completed the structured internship milestone for",
                "signatoryName": "Dr. Vikram Seth",
                "signatoryTitle": "Dean of Analytics",
                "accentColor": "#1E3A8A",
            },
            format="json",
        )
        self.assertEqual(tpl_res.status_code, 200)
        self.assertEqual(CertificateTemplate.objects.get(id=1).organisation, "Beat Quantum Academy")
        admin_certs = self.client.get("/api/hr/certificates/")
        self.assertEqual(admin_certs.status_code, 200)
        self.assertGreaterEqual(len(admin_certs.data), 2)

        # 7. HR approves Period 1 and Period 2 certificates -> generates 2 unique PDFs with distinct IDs & dates
        self.client.force_authenticate(user=self.hr)
        app_p1 = self.client.post(f"/api/hr/certificates/{cert_p1_id}/approve/", {}, format="json")
        self.assertEqual(app_p1.status_code, 200)
        app_p2 = self.client.post(f"/api/hr/certificates/{cert_p2_id}/approve/", {}, format="json")
        self.assertEqual(app_p2.status_code, 200)

        cert1_num = app_p1.data["certificate_number"]
        cert2_num = app_p2.data["certificate_number"]
        self.assertNotEqual(cert1_num, cert2_num)
        self.assertIn("-P1-", cert1_num)
        self.assertIn("-P2-", cert2_num)

        # Duplicate approval & duplicate completion after approval both rejected (400)
        self.assertEqual(self.client.post(f"/api/hr/certificates/{cert_p1_id}/approve/", {}, format="json").status_code, 400)
        self.client.force_authenticate(user=self.mentor)
        self.assertEqual(self.client.post(f"/api/internship-periods/{p1.id}/complete/", {}, format="json").status_code, 400)

        p1.refresh_from_db()
        p2.refresh_from_db()
        self.assertEqual(p1.status, InternshipPeriod.PeriodStatus.CERTIFICATE_APPROVED)
        self.assertEqual(p2.status, InternshipPeriod.PeriodStatus.CERTIFICATE_APPROVED)

        # Verify EmailLog & Notification created for intern upon approval
        self.assertTrue(
            EmailLog.objects.filter(
                recipient_user=beat_intern,
                subject__icontains="Internship Completion Certificate Approved",
            ).exists()
        )

        # 8. Private authorised PDF download & PDF byte-level content verification
        # Another intern cannot download beat_intern's certificate (403)
        self.client.force_authenticate(user=self.intern)
        self.assertEqual(self.client.get(f"/api/certificates/{cert_p1_id}/download/").status_code, 403)

        # beat_intern lists their certificates and downloads both Period 1 and Period 2 PDFs
        self.client.force_authenticate(user=beat_intern)
        my_certs = self.client.get("/api/intern/certificate/")
        self.assertEqual(my_certs.status_code, 200)
        approved_ids = {c["id"] for c in my_certs.data if c["status"] == "APPROVED"}
        self.assertEqual(approved_ids, {cert_p1_id, cert_p2_id})

        dl_p1 = self.client.get(f"/api/certificates/{cert_p1_id}/download/")
        self.assertEqual(dl_p1.status_code, 200)
        self.assertEqual(dl_p1["Content-Type"], "application/pdf")
        pdf1_bytes = dl_p1.content
        self.assertTrue(pdf1_bytes.startswith(b"%PDF"))
        for expected_text in [
            b"BEAT QUANTUM ACADEMY",
            b"Rohan Menon",
            b"Data Analytics Mastery Track",
            b"Dr. Vikram Seth",
            b"Internship 1",
            str(p1.start_date).encode(),
            str(p1.end_date).encode(),
            cert1_num.encode(),
        ]:
            self.assertIn(expected_text, pdf1_bytes)

        dl_p2 = self.client.get(f"/api/certificates/{cert_p2_id}/download/")
        self.assertEqual(dl_p2.status_code, 200)
        pdf2_bytes = dl_p2.content
        for expected_text in [
            b"Rohan Menon",
            b"Internship 2",
            str(p2.start_date).encode(),
            str(p2.end_date).encode(),
            cert2_num.encode(),
        ]:
            self.assertIn(expected_text, pdf2_bytes)

        # 9. Verify ActivityLog recorded completion, template update, approval, and rejection
        logged_actions = set(ActivityLog.objects.values_list("action", flat=True))
        for expected_action in [
            "INTERNSHIP_PERIOD_COMPLETED",
            "CERTIFICATE_TEMPLATE_UPDATED",
            "CERTIFICATE_APPROVED",
            "CERTIFICATE_REJECTED",
        ]:
            self.assertIn(expected_action, logged_actions)

    def test_phase6_notifications_domain_events_deadline_reminders_dedup_and_email_retry(self):
        from datetime import date
        from unittest.mock import patch
        from django.conf import settings
        from .models import EmailLog, ActivityLog
        from .events import DomainEventType, dispatch_domain_event

        # 1. Verify configurable timezone defaults to Asia/Kolkata
        self.assertEqual(settings.PORTAL_TIMEZONE, "Asia/Kolkata")
        self.assertEqual(settings.CELERY_TIMEZONE, "Asia/Kolkata")

        other_intern = User.objects.create_user(
            username="other_intern_p6",
            email="other.p6@test.local",
            password="password123",
            role=UserRole.INTERN,
            first_name="Kiran",
            last_name="Rao",
            assigned_mentor=self.mentor,
        )

        # 2. Central domain event layer creates Notification + EmailLog from same event_id and deduplicates
        ev1 = dispatch_domain_event(
            DomainEventType.PROJECT_ASSIGNED,
            entity_id="smoke-dedup-1",
            recipients=[self.intern, self.intern],  # duplicate recipient in same dispatch
            title="Dedup Check Event",
            message="Single portal + email delivery only.",
            link="/intern/projects",
        )
        self.assertEqual(ev1["created_count"], 1)
        self.assertEqual(ev1["skipped_duplicates"], 0)

        ev1_repeat = dispatch_domain_event(
            DomainEventType.PROJECT_ASSIGNED,
            entity_id="smoke-dedup-1",
            recipients=[self.intern],
            title="Dedup Check Event",
            message="Single portal + email delivery only.",
            link="/intern/projects",
        )
        self.assertEqual(ev1_repeat["created_count"], 0)
        self.assertEqual(ev1_repeat["skipped_duplicates"], 1)
        self.assertEqual(Notification.objects.filter(event_id=ev1["event_id"]).count(), 1)
        self.assertEqual(EmailLog.objects.filter(event_id=ev1["event_id"]).count(), 1)

        # 3. FRD 5.2 Triggers & Correct Recipients across lifecycle
        self.client.force_authenticate(user=self.mentor)
        proj = Project.objects.create(
            created_by=self.mentor,
            title="Retention Forecasting Pipeline",
            instructions="Build churn model",
            duration_value=2,
            duration_unit="WEEKS",
        )
        # Assign project with original due_date = 2027-03-10 -> notifies self.intern ONLY
        assign_res = self.client.post(
            "/api/mentor/assignments/",
            {
                "project": proj.id,
                "intern": self.intern.id,
                "assigned_date": "2027-03-01",
                "due_date": "2027-03-10",
            },
            format="json",
        )
        self.assertEqual(assign_res.status_code, 201)
        assignment_id = assign_res.data["id"]
        assign_event_id = f"project_assigned:assignment:{assignment_id}"
        self.assertEqual(list(Notification.objects.filter(event_id=assign_event_id).values_list("recipient_id", flat=True)), [self.intern.id])
        self.assertEqual(EmailLog.objects.filter(event_id=assign_event_id, recipient_user=self.intern).count(), 1)

        # Intern requests extension to 2027-03-15 -> notifies self.mentor ONLY
        self.client.force_authenticate(user=self.intern)
        ext_res = self.client.post(
            "/api/intern/extensions/",
            {
                "assignment": assignment_id,
                "reason": "Need extra time for cross-validation",
                "requested_date": "2027-03-15",
            },
            format="json",
        )
        self.assertEqual(ext_res.status_code, 201)
        ext_id = ext_res.data["id"]
        ext_req_event_id = f"extension_requested:extension:{ext_id}"
        self.assertEqual(list(Notification.objects.filter(event_id=ext_req_event_id).values_list("recipient_id", flat=True)), [self.mentor.id])

        # Mentor approves extension to 2027-03-15 -> notifies self.intern ONLY & updates due_date
        self.client.force_authenticate(user=self.mentor)
        ext_app = self.client.post(
            f"/api/mentor/extensions/{ext_id}/respond/",
            {"status": "APPROVED", "revised_due_date": "2027-03-15", "mentor_notes": "Approved"},
            format="json",
        )
        self.assertEqual(ext_app.status_code, 200)
        ext_app_event_id = f"extension_approved:extension:{ext_id}"
        self.assertEqual(list(Notification.objects.filter(event_id=ext_app_event_id).values_list("recipient_id", flat=True)), [self.intern.id])

        # 4. Daily 09:00 AM Deadline Reminder uses EXTENDED approved due date (NOT original) & deduplicates!
        # Day before ORIGINAL due date (2027-03-09) -> must send 0 reminders!
        orig_day_check = send_daily_deadline_reminders(reference_date=date(2027, 3, 9))
        self.assertEqual(orig_day_check["sent"], 0)
        self.assertEqual(orig_day_check["timezone"], "Asia/Kolkata")

        # Day before EXTENDED approved due date (2027-03-14 for 2027-03-15) -> sends 1 reminder to self.intern
        ext_day_check_1 = send_daily_deadline_reminders(reference_date=date(2027, 3, 14), tz_name="Asia/Kolkata")
        self.assertEqual(ext_day_check_1["sent"], 1)
        self.assertEqual(ext_day_check_1["skipped_duplicates"], 0)
        rem_event_id = f"deadline_reminder:assignment:{assignment_id}:2027-03-15"
        self.assertEqual(list(Notification.objects.filter(event_id=rem_event_id).values_list("recipient_id", flat=True)), [self.intern.id])
        self.assertEqual(EmailLog.objects.filter(event_id=rem_event_id, recipient_user=self.intern).count(), 1)

        # Running the 09:00 AM reminder a second time on the same day -> 0 sent, 1 duplicate skipped!
        ext_day_check_2 = send_daily_deadline_reminders(reference_date=date(2027, 3, 14))
        self.assertEqual(ext_day_check_2["sent"], 0)
        self.assertEqual(ext_day_check_2["skipped_duplicates"], 1)
        self.assertEqual(Notification.objects.filter(event_id=rem_event_id).count(), 1)
        self.assertEqual(EmailLog.objects.filter(event_id=rem_event_id).count(), 1)

        # Past the extended due date (2027-03-16) -> marks OVERDUE and notifies BOTH intern & mentor (de-duplicated)
        overdue_run = send_daily_deadline_reminders(reference_date=date(2027, 3, 16))
        self.assertEqual(overdue_run["overdue_marked"], 1)
        overdue_event_id = f"assignment_overdue:assignment:{assignment_id}:2027-03-15"
        overdue_recipients = set(Notification.objects.filter(event_id=overdue_event_id).values_list("recipient_id", flat=True))
        self.assertEqual(overdue_recipients, {self.intern.id, self.mentor.id})

        # Intern submits deliverable -> notifies mentor ONLY
        self.client.force_authenticate(user=self.intern)
        sub_res = self.client.post(
            f"/api/intern/assignments/{assignment_id}/submit/",
            {"submission_notes": "Final churn pipeline submitted"},
            format="json",
        )
        self.assertEqual(sub_res.status_code, 200)
        sub_id = sub_res.data["submissions"][0]["id"]
        sub_event_id = f"project_submitted:submission:{sub_id}"
        self.assertEqual(list(Notification.objects.filter(event_id=sub_event_id).values_list("recipient_id", flat=True)), [self.mentor.id])

        # Mentor adds dated note -> notifies intern ONLY
        self.client.force_authenticate(user=self.mentor)
        note_res = self.client.post(
            f"/api/mentor/interns/{self.intern.id}/notes/",
            {"content": "Great feature engineering!", "note_date": "2027-03-16"},
            format="json",
        )
        self.assertEqual(note_res.status_code, 201)
        note_event_id = f"mentor_note_added:mentor_note:{note_res.data['id']}"
        self.assertEqual(list(Notification.objects.filter(event_id=note_event_id).values_list("recipient_id", flat=True)), [self.intern.id])

        # Mentor marks internship completed -> notifies HR & Admin (NOT intern)
        comp_res = self.client.post(f"/api/mentor/interns/{self.intern.id}/complete-internship/", {}, format="json")
        self.assertEqual(comp_res.status_code, 201)
        cert_id = comp_res.data["id"]
        comp_event_id = f"internship_completed:certificate:{cert_id}"
        comp_recipients = set(Notification.objects.filter(event_id=comp_event_id).values_list("recipient_id", flat=True))
        self.assertIn(self.hr.id, comp_recipients)
        self.assertIn(self.admin.id, comp_recipients)
        self.assertNotIn(self.intern.id, comp_recipients)

        # HR approves certificate -> notifies intern ONLY
        self.client.force_authenticate(user=self.hr)
        app_res = self.client.post(f"/api/hr/certificates/{cert_id}/approve/", {}, format="json")
        self.assertEqual(app_res.status_code, 200)
        cert_event_id = f"certificate_approved:certificate:{cert_id}"
        self.assertEqual(list(Notification.objects.filter(event_id=cert_event_id).values_list("recipient_id", flat=True)), [self.intern.id])

        # 5. Notification Centre: per-user scoping, read/unread filters, mark-read, mark-unread, mark-all-read
        other_notif = Notification.objects.create(
            event_id="other-intern-private-notif",
            recipient=other_intern,
            title="Private Notice for Kiran",
            message="Only Kiran should see this",
            notification_type="GENERAL",
        )
        self.client.force_authenticate(user=self.intern)
        my_notifs = self.client.get("/api/notifications/")
        self.assertEqual(my_notifs.status_code, 200)
        my_notif_ids = {n["id"] for n in my_notifs.data}
        self.assertNotIn(other_notif.id, my_notif_ids)

        # Cannot mark another user's notification as read (404 due to queryset scoping)
        self.assertEqual(self.client.post(f"/api/notifications/{other_notif.id}/mark-read/").status_code, 404)

        unread_before = self.client.get("/api/notifications/unread-count/").data["unread_count"]
        self.assertGreaterEqual(unread_before, 4)

        first_id = my_notifs.data[0]["id"]
        self.assertEqual(self.client.post(f"/api/notifications/{first_id}/mark-read/").status_code, 200)
        self.assertEqual(self.client.get("/api/notifications/?is_read=true").data[0]["id"], first_id)

        self.assertEqual(self.client.post(f"/api/notifications/{first_id}/mark-unread/").status_code, 200)
        self.assertEqual(self.client.post("/api/notifications/mark-all-read/").status_code, 200)
        self.assertEqual(self.client.get("/api/notifications/unread-count/").data["unread_count"], 0)

        # 6. EmailLog FAILED status capture + Admin/HR retry endpoint
        # Intern cannot access EmailLog governance endpoint (403)
        self.assertEqual(self.client.get("/api/admin/email-logs/").status_code, 403)

        with patch("portal.services.send_mail", side_effect=RuntimeError("SMTP 503 temporary outage")):
            dispatch_domain_event(
                DomainEventType.MENTOR_NOTE_ADDED,
                entity_id="smtp-fail-demo",
                recipients=[self.intern],
                title="SMTP Failure Simulation",
                message="Testing EmailLog FAILED status and retry flow.",
                link="/intern/dashboard",
            )

        failed_log = EmailLog.objects.get(event_id="mentor_note_added:smtp-fail-demo")
        self.assertEqual(failed_log.status, EmailLog.DeliveryStatus.FAILED)
        self.assertIn("SMTP 503", failed_log.error_message)
        self.assertEqual(failed_log.retry_count, 0)

        # Admin lists FAILED logs and retries delivery -> succeeds, retry_count=1, status=SENT
        self.client.force_authenticate(user=self.admin)
        failed_list = self.client.get("/api/admin/email-logs/?status=FAILED")
        self.assertEqual(failed_list.status_code, 200)
        self.assertTrue(any(row["id"] == failed_log.id for row in failed_list.data))

        retry_res = self.client.post(f"/api/admin/email-logs/{failed_log.id}/retry/")
        self.assertEqual(retry_res.status_code, 200)
        self.assertEqual(retry_res.data["status"], "SENT")
        self.assertEqual(retry_res.data["retry_count"], 1)
        self.assertEqual(retry_res.data["error_message"], "")
        self.assertTrue(ActivityLog.objects.filter(action="EMAIL_LOG_RETRIED", entity_id=str(failed_log.id)).exists())

    def test_phase7_attendance_config_flags_overnight_multi_session_report_and_manual_correction(self):
        from datetime import datetime, date
        from zoneinfo import ZoneInfo
        from django.test import override_settings
        from .models import StaffAttendance, ActivityLog
        from .tasks import flag_or_autoclose_forgotten_attendance_sessions

        ist = ZoneInfo("Asia/Kolkata")

        # 1. Role config flag: disabling INTERN in ATTENDANCE_ENABLED_ROLES blocks intern punch-in with 403
        self.client.force_authenticate(user=self.intern)
        with override_settings(ATTENDANCE_ENABLED_ROLES=["HR", "MENTOR", "ADMIN"]):
            blocked_in = self.client.post("/api/attendance/punch-in/", {}, format="json")
            self.assertEqual(blocked_in.status_code, 403)
            today_disabled = self.client.get("/api/attendance/today/")
            self.assertFalse(today_disabled.data["attendance_enabled_for_role"])

        # Default config includes INTERN -> allowed; client-spoofed timestamps are IGNORED (server-side only)
        bad_out = self.client.post("/api/attendance/punch-out/", {}, format="json")
        self.assertEqual(bad_out.status_code, 400)

        s1_in = self.client.post(
            "/api/attendance/punch-in/",
            {"punch_in_time": "2020-01-01T00:00:00Z", "date": "2020-01-01", "notes": "Morning session"},
            format="json",
        )
        self.assertEqual(s1_in.status_code, 201)
        self.assertNotEqual(str(s1_in.data["date"]), "2020-01-01")  # server-side timestamp enforced

        # Double punch-in while open session exists -> strictly blocked (400)
        dup_in = self.client.post("/api/attendance/punch-in/", {}, format="json")
        self.assertEqual(dup_in.status_code, 400)

        # Direct POST / PUT on /api/attendance/ blocked (405) to enforce server-side timestamps & correction reason
        self.assertEqual(self.client.post("/api/attendance/", {}, format="json").status_code, 405)

        # Punch-out succeeds
        s1_out = self.client.post("/api/attendance/punch-out/", {}, format="json")
        self.assertEqual(s1_out.status_code, 200)

        # Multiple sessions per day config flag:
        # When disabled -> second same-day session blocked (400)
        with override_settings(ATTENDANCE_ALLOW_MULTIPLE_SESSIONS_PER_DAY=False):
            self.assertEqual(self.client.post("/api/attendance/punch-in/", {}, format="json").status_code, 400)

        # When enabled (default True) -> second session same day allowed
        s2_in = self.client.post("/api/attendance/punch-in/", {"notes": "Afternoon session"}, format="json")
        self.assertEqual(s2_in.status_code, 201)
        s2_out = self.client.post("/api/attendance/punch-out/", {}, format="json")
        self.assertEqual(s2_out.status_code, 200)

        # 2. Overnight session & accurate daily/monthly total hours calculation
        # Create two sessions on 2027-04-01 for mentor:
        #   Session A: 09:00 -> 12:30 (3.50 hrs)
        #   Session B (overnight): 22:00 -> 2027-04-02 06:30 (8.50 hrs)
        # Total for 2027-04-01 = 12.00 hrs!
        rec_day = StaffAttendance.objects.create(
            user=self.mentor,
            role=UserRole.MENTOR,
            date=date(2027, 4, 1),
            punch_in_time=datetime(2027, 4, 1, 9, 0, tzinfo=ist),
            punch_out_time=datetime(2027, 4, 1, 12, 30, tzinfo=ist),
        )
        rec_overnight = StaffAttendance.objects.create(
            user=self.mentor,
            role=UserRole.MENTOR,
            date=date(2027, 4, 1),
            punch_in_time=datetime(2027, 4, 1, 22, 0, tzinfo=ist),
            punch_out_time=datetime(2027, 4, 2, 6, 30, tzinfo=ist),
        )
        self.assertEqual(float(rec_day.total_working_hours), 3.5)
        self.assertEqual(float(rec_overnight.total_working_hours), 8.5)
        self.assertEqual(rec_overnight.working_hours_display, "8h 30m")

        # Add another day in same month for mentor (2027-04-03: 4.00 hrs) -> Monthly total = 16.00 hrs across 2 days, 3 sessions
        StaffAttendance.objects.create(
            user=self.mentor,
            role=UserRole.MENTOR,
            date=date(2027, 4, 3),
            punch_in_time=datetime(2027, 4, 3, 10, 0, tzinfo=ist),
            punch_out_time=datetime(2027, 4, 3, 14, 0, tzinfo=ist),
        )

        # 3. Forgotten punch-out detection (flagging mode + auto-close mode)
        forgotten = StaffAttendance.objects.create(
            user=self.hr,
            role=UserRole.HR,
            date=date(2027, 4, 1),
            punch_in_time=datetime(2027, 4, 1, 8, 0, tzinfo=ist),
            punch_out_time=None,
        )
        flag_res = flag_or_autoclose_forgotten_attendance_sessions(
            reference_time=datetime(2027, 4, 2, 10, 0, tzinfo=ist),
            max_open_hours=16,
            auto_close=False,
        )
        self.assertEqual(flag_res["flagged_count"], 1)
        forgotten.refresh_from_db()
        self.assertTrue(forgotten.is_flagged_missing_punch_out)
        self.assertEqual(forgotten.status, StaffAttendance.AttendanceStatus.MISSED_PUNCH_OUT)
        self.assertIsNone(forgotten.punch_out_time)

        # Auto-close mode closes the stale open session at punch_in + 16h
        autoclose_res = flag_or_autoclose_forgotten_attendance_sessions(
            reference_time=datetime(2027, 4, 2, 10, 0, tzinfo=ist),
            max_open_hours=16,
            auto_close=True,
        )
        self.assertEqual(autoclose_res["auto_closed_count"], 1)
        forgotten.refresh_from_db()
        self.assertTrue(forgotten.auto_closed)
        self.assertEqual(float(forgotten.total_working_hours), 16.0)

        # 4. Role scoping: Intern & Mentor cannot access HR/Admin report, CSV export, or manual correction (403)
        self.client.force_authenticate(user=self.intern)
        self.assertEqual(self.client.get("/api/attendance/report/").status_code, 403)
        self.assertEqual(self.client.get("/api/attendance/export/?format=csv").status_code, 403)
        self.assertEqual(
            self.client.post(f"/api/attendance/{forgotten.id}/correct/", {"reason": "Attempt"}, format="json").status_code,
            403,
        )
        # Intern history only shows intern's own records (never mentor's or HR's)
        intern_list = self.client.get("/api/attendance/")
        self.assertEqual(intern_list.status_code, 200)
        self.assertTrue(all(r["user"] == self.intern.id for r in intern_list.data["records"]))

        self.client.force_authenticate(user=self.mentor)
        self.assertEqual(self.client.get("/api/attendance/report/").status_code, 403)
        mentor_list = self.client.get("/api/attendance/")
        self.assertTrue(all(r["user"] == self.mentor.id for r in mentor_list.data["records"]))
        self.assertTrue(any(r["id"] == rec_overnight.id and r["is_overnight"] is True for r in mentor_list.data["records"]))

        # 5. HR/Admin Report with filters (role, user, date range), daily & monthly summaries, and CSV export
        self.client.force_authenticate(user=self.hr)
        rep = self.client.get(
            f"/api/attendance/report/?role=MENTOR&user={self.mentor.id}&date_from=2027-04-01&date_to=2027-04-30"
        )
        self.assertEqual(rep.status_code, 200)
        self.assertEqual(rep.data["totals"]["total_sessions"], 3)
        self.assertEqual(rep.data["totals"]["total_hours"], 16.0)

        # Daily summary for 2027-04-01 sums daytime (3.5h) + overnight (8.5h) = 12.0h across 2 sessions
        day_apr1 = next(d for d in rep.data["daily_summary"] if d["date"] == "2027-04-01")
        self.assertEqual(day_apr1["sessions_count"], 2)
        self.assertEqual(day_apr1["total_hours"], 12.0)

        # Monthly summary for 2027-04 sums 16.0h across 2 distinct days and 3 sessions
        mon_apr = next(m for m in rep.data["monthly_summary"] if m["month"] == "2027-04")
        self.assertEqual(mon_apr["days_present"], 2)
        self.assertEqual(mon_apr["sessions_count"], 3)
        self.assertEqual(mon_apr["total_hours"], 16.0)

        # CSV export succeeds with 200 text/csv and includes filtered mentor rows
        csv_res = self.client.get("/api/attendance/export/?format=csv&role=MENTOR&date_from=2027-04-01&date_to=2027-04-30")
        self.assertEqual(csv_res.status_code, 200)
        self.assertIn("text/csv", csv_res["Content-Type"])
        csv_text = csv_res.content.decode("utf-8")
        self.assertIn("David Mentor", csv_text)
        self.assertIn("8.50 hrs", csv_text)

        # 6. HR/Admin Manual Correction: mandatory reason enforced & audit logged to ActivityLog
        no_reason = self.client.post(
            f"/api/attendance/{forgotten.id}/correct/",
            {"punch_out_time": datetime(2027, 4, 1, 17, 0, tzinfo=ist).isoformat(), "reason": "   "},
            format="json",
        )
        self.assertEqual(no_reason.status_code, 400)

        good_corr = self.client.post(
            f"/api/attendance/{forgotten.id}/correct/",
            {
                "punch_out_time": datetime(2027, 4, 1, 17, 0, tzinfo=ist).isoformat(),
                "status": "Present",
                "reason": "Verified swipe-out at 17:00 IST with security desk",
            },
            format="json",
        )
        self.assertEqual(good_corr.status_code, 200)
        self.assertEqual(float(good_corr.data["total_working_hours"]), 9.0)
        self.assertTrue(good_corr.data["is_manually_corrected"])
        self.assertFalse(good_corr.data["is_flagged_missing_punch_out"])
        self.assertEqual(good_corr.data["correction_reason"], "Verified swipe-out at 17:00 IST with security desk")
        self.assertTrue(
            ActivityLog.objects.filter(
                action="ATTENDANCE_MANUAL_CORRECTION",
                entity_id=str(forgotten.id),
            ).exists()
        )

    def test_phase8_dashboards_kpi_counts_mentor_scoping_and_structure_crud_permissions(self):
        from .models import InternshipStructure, InternshipPeriod, StaffAttendance

        # 1. Create a second mentor and assign interns across departments & sources
        mentor_b = User.objects.create_user(
            username="mentor_b_p8",
            email="mentor.b.p8@test.local",
            password="password123",
            role=UserRole.MENTOR,
            first_name="Priya",
            last_name="Lead",
        )
        # self.intern is already assigned to self.mentor -> set Data Analytics + BEAT
        self.intern.department = "Data Analytics"
        self.intern.source = "BEAT"
        self.intern.save()

        intern_m1 = User.objects.create_user(
            username="intern_m1_p8",
            email="intern.m1.p8@test.local",
            password="password123",
            role=UserRole.INTERN,
            first_name="Aarav",
            last_name="One",
            department="Data Science",
            source="Direct DatGUC",
            assigned_mentor=self.mentor,
        )
        intern_m2 = User.objects.create_user(
            username="intern_m2_p8",
            email="intern.m2.p8@test.local",
            password="password123",
            role=UserRole.INTERN,
            first_name="Meera",
            last_name="Two",
            department="Financial Analytics",
            source="BEAT",
            assigned_mentor=mentor_b,
        )
        unassigned_intern = User.objects.create_user(
            username="intern_unassigned_p8",
            email="intern.unassigned.p8@test.local",
            password="password123",
            role=UserRole.INTERN,
            first_name="Dev",
            last_name="Unassigned",
            department="HR Analytics",
            source="Direct DatGUC",
            assigned_mentor=None,
        )

        # Create projects and assignments for mentor 1 vs mentor 2
        p_da_1 = Project.objects.create(created_by=self.mentor, title="DA Cohort 1", department="Data Analytics", instructions="Do 1")
        p_da_2 = Project.objects.create(created_by=self.mentor, title="DA Cohort 2", department="Data Analytics", instructions="Do 2")
        p_fin = Project.objects.create(created_by=mentor_b, title="Fin Risk Model", department="Financial Analytics", instructions="Do Fin")

        today = timezone.localdate(timezone.now())
        ProjectAssignment.objects.create(
            project=p_da_1, intern=self.intern, mentor=self.mentor,
            assigned_date=today, due_date=today + timedelta(days=7),
            status=ProjectAssignmentStatus.COMPLETED, score=92,
        )
        ProjectAssignment.objects.create(
            project=p_da_2, intern=intern_m1, mentor=self.mentor,
            assigned_date=today, due_date=today + timedelta(days=7),
            status=ProjectAssignmentStatus.SUBMITTED,
        )
        ProjectAssignment.objects.create(
            project=p_fin, intern=intern_m2, mentor=mentor_b,
            assigned_date=today, due_date=today + timedelta(days=7),
            status=ProjectAssignmentStatus.ASSIGNED,
        )

        # Pending certificate for HR dashboard certification section
        Certificate.objects.create(intern=self.intern, status="PENDING")

        # Attendance today: intern_m1 (mentor 1's intern) and intern_m2 (mentor 2's intern) punched in
        now = timezone.now()
        StaffAttendance.objects.create(user=intern_m1, role=UserRole.INTERN, date=today, punch_in_time=now)
        StaffAttendance.objects.create(user=intern_m2, role=UserRole.INTERN, date=today, punch_in_time=now)

        # 2. Verify HR Dashboard KPIs, certification section, mentor distribution, dept/source breakdown, attendance today
        self.client.force_authenticate(user=self.hr)
        hr_dash = self.client.get("/api/hr/dashboard/")
        self.assertEqual(hr_dash.status_code, 200)
        hr_kpis = hr_dash.data["kpis"]
        self.assertEqual(hr_kpis["total_mentors"], 2)
        self.assertEqual(hr_kpis["total_interns"], 4)
        self.assertEqual(hr_kpis["interns_without_mentors"], 1)
        self.assertEqual(hr_kpis["total_projects_assigned"], 3)
        self.assertEqual(hr_kpis["completed_projects"], 1)
        self.assertEqual(hr_kpis["pending_certificate_approvals"], 1)
        self.assertIn("completed_internships", hr_kpis)
        self.assertIn("active_internships", hr_kpis)
        self.assertGreaterEqual(hr_kpis["completed_internships"], 1)
        self.assertEqual(len(hr_dash.data["pending_certificates"]), 1)
        self.assertEqual(hr_dash.data["attendance_today"]["present_today"], 2)

        mentor_dist_map = {m["mentor_id"]: m["intern_count"] for m in hr_dash.data["mentor_distribution"]}
        self.assertEqual(mentor_dist_map[self.mentor.id], 2)
        self.assertEqual(mentor_dist_map[mentor_b.id], 1)

        dept_map = {d["department"]: d["intern_count"] for d in hr_dash.data["department_breakdown"]}
        self.assertEqual(dept_map["Data Analytics"], 1)
        self.assertEqual(dept_map["Data Science"], 1)
        self.assertEqual(dept_map["Financial Analytics"], 1)
        self.assertEqual(dept_map["HR Analytics"], 1)

        src_map = {s["source"]: s["intern_count"] for s in hr_dash.data["source_breakdown"]}
        self.assertEqual(src_map["BEAT"], 2)
        self.assertEqual(src_map["Direct DatGUC"], 2)

        # 3. Verify Admin Dashboard KPIs + breakdowns + attendance today
        self.client.force_authenticate(user=self.admin)
        admin_dash = self.client.get("/api/admin/dashboard/")
        self.assertEqual(admin_dash.status_code, 200)
        self.assertEqual(admin_dash.data["kpis"]["total_hr"], 1)
        self.assertEqual(admin_dash.data["kpis"]["total_mentors"], 2)
        self.assertEqual(admin_dash.data["kpis"]["total_interns"], 4)
        self.assertEqual(admin_dash.data["kpis"]["completed_assignments"], 1)
        self.assertEqual(admin_dash.data["kpis"]["total_assignments"], 3)
        self.assertEqual(admin_dash.data["attendance_today"]["present_today"], 2)
        self.assertEqual(len(admin_dash.data["mentor_distribution"]), 2)

        # 4. Verify Mentor Dashboard STRICTLY scoped to own interns (zero leakage from mentor_b!)
        self.client.force_authenticate(user=self.mentor)
        m1_dash = self.client.get("/api/mentor/dashboard/")
        self.assertEqual(m1_dash.status_code, 200)
        self.assertEqual(m1_dash.data["kpis"]["total_assigned_interns"], 2)
        self.assertEqual(m1_dash.data["kpis"]["total_projects_assigned"], 2)
        self.assertEqual(m1_dash.data["kpis"]["completed_projects"], 1)
        self.assertEqual(m1_dash.data["kpis"]["projects_awaiting_evaluation"], 1)
        self.assertEqual(m1_dash.data["kpis"]["pending_corrections"], 0)
        self.assertEqual(m1_dash.data["kpis"]["resubmission_reviews"], 0)
        self.assertEqual(len(m1_dash.data["intern_progress"]), 2)
        self.assertEqual(m1_dash.data["attendance_today"]["interns_present_today"], 1)
        m1_depts = {d["department"] for d in m1_dash.data["department_breakdown"]}
        self.assertEqual(m1_depts, {"Data Analytics", "Data Science"})
        self.assertNotIn("Financial Analytics", m1_depts)

        # Verify Intern Profile returns distinct internship_overview (INT-15)
        self.client.force_authenticate(user=self.intern)
        intern_prof = self.client.get("/api/intern/profile/")
        self.assertEqual(intern_prof.status_code, 200)
        self.assertIn("internship_overview", intern_prof.data)
        self.assertTrue(intern_prof.data["internship_overview"]["distinct_from_project_completion"])
        self.assertIn("overall_status", intern_prof.data["internship_overview"])

        self.client.force_authenticate(user=mentor_b)
        m2_dash = self.client.get("/api/mentor/dashboard/")
        self.assertEqual(m2_dash.status_code, 200)
        self.assertEqual(m2_dash.data["kpis"]["total_assigned_interns"], 1)
        self.assertEqual(m2_dash.data["kpis"]["total_projects_assigned"], 1)
        self.assertEqual(m2_dash.data["kpis"]["completed_projects"], 0)
        self.assertEqual(m2_dash.data["attendance_today"]["interns_present_today"], 1)

        # 5. Internship Structure: 6 seeded departments, BEAT 4x1M display, Actual vs Planned, CRUD RBAC, & feeds Phase 2
        self.client.force_authenticate(user=self.admin)
        s_list = self.client.get("/api/internship-structures/")
        self.assertEqual(s_list.status_code, 200)
        seeded_depts = {row["department"] for row in s_list.data}
        for canonical in [
            "HR Analytics", "Data Analytics", "Data Science",
            "Financial Analytics", "Healthcare Analytics", "Other",
        ]:
            self.assertIn(canonical, seeded_depts)

        beat_da = next(r for r in s_list.data if r["department"] == "Data Analytics" and r["source"] == "BEAT")
        self.assertEqual(beat_da["display_duration"], "4 Months (4 × 1-Month)")
        self.assertEqual(beat_da["planned_projects_count"], 4)
        self.assertEqual(beat_da["actual_projects_count"], 2)  # p_da_1 & p_da_2 created above!

        # Admin full CRUD: CREATE (201) -> EDIT (200) -> DELETE (204)
        created_struct = self.client.post(
            "/api/internship-structures/",
            {
                "department": "Healthcare Analytics",
                "source": "BEAT",
                "total_duration_months": 3,
                "number_of_projects": 3,
                "description": "Custom BEAT Healthcare track",
            },
            format="json",
        )
        self.assertEqual(created_struct.status_code, 201)
        struct_id = created_struct.data["id"]

        # HR: VIEW (200) & EDIT (200), but CREATE (403) and DELETE (403) BLOCKED!
        self.client.force_authenticate(user=self.hr)
        self.assertEqual(self.client.get("/api/internship-structures/").status_code, 200)
        hr_create = self.client.post(
            "/api/internship-structures/",
            {"department": "Other", "source": "BEAT", "total_duration_months": 2, "number_of_projects": 2},
            format="json",
        )
        self.assertEqual(hr_create.status_code, 403)
        hr_delete = self.client.delete(f"/api/internship-structures/{struct_id}/")
        self.assertEqual(hr_delete.status_code, 403)

        # HR edits HR Analytics structure to 3 months / 3 projects -> feeds Phase 2 allocation!
        hr_struct = InternshipStructure.objects.get(department="HR Analytics", source="ALL")
        hr_edit = self.client.patch(
            f"/api/internship-structures/{hr_struct.id}/",
            {"total_duration_months": 3, "number_of_projects": 3},
            format="json",
        )
        self.assertEqual(hr_edit.status_code, 200)
        self.assertEqual(hr_edit.data["total_duration_months"], 3)

        # Registering a new HR Analytics intern now receives 3-month allocation driven by edited structure!
        new_hr_intern = self.client.post(
            "/api/hr/interns/",
            {
                "full_name": "Nisha Rao",
                "email": "nisha.rao.p8@test.local",
                "phone": "+91 9000112233",
                "department": "HR Analytics",
                "source": "Direct DatGUC",
                "start_date": "2027-05-01",
            },
            format="json",
        )
        self.assertEqual(new_hr_intern.status_code, 201)
        self.assertEqual(new_hr_intern.data["duration"], "3 Months")
        hr_periods = InternshipPeriod.objects.filter(intern_id=new_hr_intern.data["id"]).order_by("period_number")
        self.assertEqual(hr_periods.count(), 3)
        self.assertEqual(str(hr_periods.first().start_date), "2027-05-01")
        self.assertEqual(str(hr_periods.last().end_date), "2027-07-31")
        from .models import Internship
        self.assertEqual(Internship.objects.get(intern_id=new_hr_intern.data["id"]).duration_months, 3)

        # Mentor & Intern: READ-ONLY (GET 200; POST/PATCH/DELETE 403)
        for ro_user in [self.mentor, self.intern]:
            self.client.force_authenticate(user=ro_user)
            self.assertEqual(self.client.get("/api/internship-structures/").status_code, 200)
            self.assertEqual(
                self.client.post(
                    "/api/internship-structures/",
                    {"department": "Other", "source": "BEAT", "total_duration_months": 1, "number_of_projects": 1},
                    format="json",
                ).status_code,
                403,
            )
            self.assertEqual(
                self.client.patch(f"/api/internship-structures/{struct_id}/", {"number_of_projects": 5}, format="json").status_code,
                403,
            )
            self.assertEqual(self.client.delete(f"/api/internship-structures/{struct_id}/").status_code, 403)

        # Admin DELETE succeeds (204)
        self.client.force_authenticate(user=self.admin)
        self.assertEqual(self.client.delete(f"/api/internship-structures/{struct_id}/").status_code, 204)

    def test_phase9_branding_logo_emails_certificate_pdf_and_admin_sync(self):
        from django.core import mail
        from .models import SiteSetting, WebsiteBranding
        from .events import DomainEventType, dispatch_domain_event

        # 1. Public config reports placeholder status when /assets/logo.* is absent
        pub_before = self.client.get("/api/public/website-config/")
        self.assertEqual(pub_before.status_code, 200)
        self.assertIn("logo_source_meta", pub_before.data)
        self.assertEqual(pub_before.data["logo_source_meta"]["dropin_path"], "assets/logo.{png,svg,webp,jpg}")

        # 2. Admin uploads a valid PNG logo & site name -> syncs WebsiteBranding AND SiteSetting(key='site_logo')
        tiny_png_data_url = (
            "data:image/png;base64,"
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
        )
        self.client.force_authenticate(user=self.admin)
        up_res = self.client.post(
            "/api/admin/branding/upload/",
            {"variant": "primary_logo", "data_url": tiny_png_data_url, "site_name": "Beat Global Academy"},
            format="json",
        )
        self.assertEqual(up_res.status_code, 200)
        self.assertEqual(up_res.data["branding"]["site_name"], "Beat Global Academy")

        site_setting = SiteSetting.objects.get(key="site_logo")
        self.assertEqual(site_setting.site_name, "Beat Global Academy")
        self.assertEqual(site_setting.logo, tiny_png_data_url)

        # Public config reflects updated logo & site_name for Header, Login, and Favicon
        pub_after = self.client.get("/api/public/website-config/")
        self.assertEqual(pub_after.data["branding"]["primary_logo"], tiny_png_data_url)
        self.assertEqual(pub_after.data["branding"]["site_name"], "Beat Global Academy")
        self.assertFalse(pub_after.data["logo_source_meta"]["using_placeholder"])

        # 3. Domain event sends branded HTML email containing the active logo & site name
        mail.outbox.clear()
        dispatch_domain_event(
            DomainEventType.MENTOR_NOTE_ADDED,
            entity_id="phase9-branded-email",
            recipients=[self.intern],
            title="Branded Portal Update",
            message="Checking branded HTML email with logo.",
            link="/intern/dashboard",
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Beat Global Academy", mail.outbox[0].subject)
        self.assertTrue(len(mail.outbox[0].alternatives) >= 1)
        html_alt, mime_type = mail.outbox[0].alternatives[0]
        self.assertEqual(mime_type, "text/html")
        self.assertIn(tiny_png_data_url, html_alt)
        self.assertIn("Beat Global Academy", html_alt)

        # 4. Certificate PDF embeds the active logo cleanly and produces a valid PDF
        self.client.force_authenticate(user=self.mentor)
        comp = self.client.post(f"/api/mentor/interns/{self.intern.id}/complete-internship/", {}, format="json")
        self.assertEqual(comp.status_code, 201)
        cert_id = comp.data["id"]

        self.client.force_authenticate(user=self.hr)
        app = self.client.post(f"/api/hr/certificates/{cert_id}/approve/", {}, format="json")
        self.assertEqual(app.status_code, 200)

        self.client.force_authenticate(user=self.intern)
        dl = self.client.get(f"/api/certificates/{cert_id}/download/")
        self.assertEqual(dl.status_code, 200)
        self.assertEqual(dl["Content-Type"], "application/pdf")
        self.assertTrue(dl.content.startswith(b"%PDF"))
        # Embedded ReportLab XObject image stream appears in PDF bytes
        self.assertIn(b"/Subtype /Image", dl.content)

    def test_phase10_security_full_rbac_matrix_file_acl_uploads_sqli_xss_and_ratelimit(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.core import mail
        from django.core.cache import cache
        from .models import Submission

        cache.clear()
        other_intern = User.objects.create_user(
            username="other_intern_p10",
            email="other.p10@test.local",
            password="password123",
            role=UserRole.INTERN,
            assigned_mentor=self.mentor,
        )
        other_mentor = User.objects.create_user(
            username="other_mentor_p10",
            email="other.mentor.p10@test.local",
            password="password123",
            role=UserRole.MENTOR,
        )

        # 1. Full RBAC Matrix across all major API endpoint groups (Anon, Intern, Mentor, HR, Admin)
        matrix = [
            # (url, anon, intern, mentor, hr, admin)
            ("/api/admin/dashboard/", 401, 403, 403, 403, 200),
            ("/api/admin/staff/", 401, 403, 403, 403, 200),
            ("/api/admin/grants/", 401, 403, 403, 403, 200),
            ("/api/admin/template/", 401, 403, 403, 403, 200),
            ("/api/admin/logs/", 401, 403, 403, 403, 200),
            ("/api/admin/branding/", 401, 403, 403, 403, 200),
            ("/api/admin/email-logs/", 401, 403, 403, 200, 200),
            ("/api/hr/dashboard/", 401, 403, 403, 200, 200),
            ("/api/hr/mentors/", 401, 403, 403, 200, 200),
            ("/api/hr/interns/", 401, 403, 403, 200, 200),
            ("/api/hr/certificates/", 401, 403, 403, 200, 200),
            ("/api/mentor/dashboard/", 401, 403, 200, 403, 200),
            ("/api/mentor/interns/", 401, 403, 200, 403, 200),
            ("/api/mentor/projects/", 401, 403, 200, 200, 200),
            ("/api/mentor/assignments/", 401, 403, 200, 403, 200),
            ("/api/intern/profile/", 401, 200, 403, 403, 200),
            ("/api/intern/assignments/", 401, 200, 403, 403, 200),
            ("/api/intern/certificate/", 401, 200, 403, 403, 200),
            ("/api/attendance/report/", 401, 403, 403, 200, 200),
            ("/api/attendance/export/?format=csv", 401, 403, 403, 200, 200),
            ("/api/notifications/", 401, 200, 200, 200, 200),
            ("/api/public/website-config/", 200, 200, 200, 200, 200),
        ]
        role_users = [None, self.intern, self.mentor, self.hr, self.admin]
        for url, *expected_codes in matrix:
            for u, exp_code in zip(role_users, expected_codes):
                self.client.force_authenticate(user=u)
                res = self.client.get(url)
                self.assertEqual(
                    res.status_code, exp_code,
                    f"RBAC mismatch on {url} for {u.role if u else 'ANON'}: got {res.status_code}, expected {exp_code}"
                )

        # 2. Upload Validation (forged PDF signature & dangerous executables rejected with 400)
        self.client.force_authenticate(user=self.mentor)
        forged_pdf = SimpleUploadedFile("fake.pdf", b"NOT_A_PDF_HEADER", content_type="application/pdf")
        bad_proj_pdf = self.client.post(
            "/api/mentor/projects/",
            {"title": "Forged PDF", "instructions": "Test", "instruction_pdf": forged_pdf},
            format="multipart",
        )
        self.assertEqual(bad_proj_pdf.status_code, 400)

        bad_exe = SimpleUploadedFile("malware.exe", b"MZ\x90\x00", content_type="application/octet-stream")
        bad_proj_ds = self.client.post(
            "/api/mentor/projects/",
            {"title": "Bad Dataset", "instructions": "Test", "data_source_file": bad_exe},
            format="multipart",
        )
        self.assertEqual(bad_proj_ds.status_code, 400)

        # Valid PDF + CSV dataset upload succeeds
        valid_pdf = SimpleUploadedFile("guide.pdf", b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF", content_type="application/pdf")
        valid_csv = SimpleUploadedFile("sales.csv", b"month,rev\nJan,1000\n", content_type="text/csv")
        ok_proj = self.client.post(
            "/api/mentor/projects/",
            {
                "title": "Private File ACL Project",
                "instructions": "Follow PDF",
                "instruction_pdf": valid_pdf,
                "data_source_file": valid_csv,
            },
            format="multipart",
        )
        self.assertEqual(ok_proj.status_code, 201)
        proj_id = ok_proj.data["id"]

        # Assign project ONLY to self.intern (NOT other_intern)
        today = timezone.localdate(timezone.now())
        assign = ProjectAssignment.objects.create(
            project_id=proj_id,
            intern=self.intern,
            mentor=self.mentor,
            assigned_date=today,
            due_date=today + timedelta(days=10),
        )

        # 3. Private File Access Control (Rule 10)
        # Anonymous -> 401
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get(f"/api/projects/{proj_id}/instruction-pdf/").status_code, 401)
        self.assertEqual(self.client.get(f"/api/projects/{proj_id}/dataset/").status_code, 401)

        # Unassigned intern -> 403 Forbidden
        self.client.force_authenticate(user=other_intern)
        self.assertEqual(self.client.get(f"/api/projects/{proj_id}/instruction-pdf/").status_code, 403)
        self.assertEqual(self.client.get(f"/api/projects/{proj_id}/dataset/").status_code, 403)

        # Assigned intern -> 200 OK with X-Content-Type-Options: nosniff
        self.client.force_authenticate(user=self.intern)
        pdf_dl = self.client.get(f"/api/projects/{proj_id}/instruction-pdf/")
        self.assertEqual(pdf_dl.status_code, 200)
        self.assertEqual(pdf_dl["X-Content-Type-Options"], "nosniff")
        self.assertTrue(pdf_dl.content.startswith(b"%PDF"))

        # Intern uploads dangerous .js file -> rejected 400; valid .csv submission -> 200
        bad_sub = SimpleUploadedFile("xss.js", b"alert(1)", content_type="application/javascript")
        self.assertEqual(
            self.client.post(
                f"/api/intern/assignments/{assign.id}/submit/",
                {"submission_file": bad_sub, "submission_notes": "Bad script"},
                format="multipart",
            ).status_code,
            400,
        )
        good_sub_file = SimpleUploadedFile("report.csv", b"col1,col2\n1,2\n", content_type="text/csv")
        sub_res = self.client.post(
            f"/api/intern/assignments/{assign.id}/submit/",
            {"submission_file": good_sub_file, "submission_notes": "Clean report"},
            format="multipart",
        )
        self.assertEqual(sub_res.status_code, 200)
        sub_id = Submission.objects.filter(assignment=assign).first().id

        # Private submission download ACL: owning intern (200), assigned mentor (200), other intern (403), other mentor (403)
        self.assertEqual(self.client.get(f"/api/submissions/{sub_id}/download/").status_code, 200)
        self.client.force_authenticate(user=self.mentor)
        self.assertEqual(self.client.get(f"/api/submissions/{sub_id}/download/").status_code, 200)
        self.client.force_authenticate(user=other_intern)
        self.assertEqual(self.client.get(f"/api/submissions/{sub_id}/download/").status_code, 403)
        self.client.force_authenticate(user=other_mentor)
        self.assertEqual(self.client.get(f"/api/submissions/{sub_id}/download/").status_code, 403)

        # 4. SQL Injection & XSS Defense Checks
        self.client.force_authenticate(user=self.hr)
        sqli_res = self.client.get("/api/hr/interns/?search=' OR '1'='1'; DROP TABLE portal_user; --")
        self.assertEqual(sqli_res.status_code, 200)
        self.assertEqual(len(sqli_res.data), 0)  # ORM parameterized, zero leakage or table drop
        self.assertGreaterEqual(User.objects.count(), 4)

        # XSS payload in mentor note is safely HTML-escaped in branded email
        mail.outbox.clear()
        self.client.force_authenticate(user=self.mentor)
        xss_note = self.client.post(
            f"/api/mentor/interns/{self.intern.id}/notes/",
            {"content": "<script>alert('xss')</script> Clean feedback"},
            format="json",
        )
        self.assertEqual(xss_note.status_code, 201)
        html_alt, _ = mail.outbox[-1].alternatives[0]
        self.assertNotIn("<script>alert('xss')</script>", html_alt)
        self.assertIn("&lt;script&gt;alert(&#x27;xss&#x27;)&lt;/script&gt;", html_alt)

        # 5. Rate Limiting on /api/auth/login/ (5 failed attempts -> 429 Too Many Requests)
        self.client.force_authenticate(user=None)
        for _ in range(5):
            r = self.client.post("/api/auth/login/", {"username": "ratelimit_p10", "password": "wrong"}, format="json")
            self.assertEqual(r.status_code, 401)
        r6 = self.client.post("/api/auth/login/", {"username": "ratelimit_p10", "password": "wrong"}, format="json")
        self.assertEqual(r6.status_code, 429)

    def test_phase10_e2e_workflows_a_to_d_including_beat_4x1m_four_certificates(self):
        from datetime import date
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .models import InternshipPeriod, CertificateRequest, Submission, ActivityLog

        # --- WORKFLOW A: Admin creates Mentor, updates CertificateTemplate, checks ActivityLog ---
        self.client.force_authenticate(user=self.admin)
        m_create = self.client.post(
            "/api/admin/staff/",
            {"name": "Ananya Menon", "email": "ananya.e2e@test.local", "role": "MENTOR", "phone": "+91 9800011223"},
            format="json",
        )
        self.assertEqual(m_create.status_code, 201)
        e2e_mentor = User.objects.get(id=m_create.data["id"])

        tpl_put = self.client.put(
            "/api/admin/template/",
            {
                "organisation": "Beat E2E Institute",
                "programTitle": "BEAT Data Analytics Cohort",
                "bodyText": "has successfully completed the structured 1-month internship period",
                "signatoryName": "Arjun Nair",
                "signatoryTitle": "Director of Analytics",
                "accentColor": "#1D4ED8",
            },
            format="json",
        )
        self.assertEqual(tpl_put.status_code, 200)

        # --- WORKFLOW B: HR registers Data Analytics + BEAT intern (4 x 1-Month periods), assigns mentor ---
        self.client.force_authenticate(user=self.hr)
        i_create = self.client.post(
            "/api/hr/interns/",
            {
                "full_name": "Siddharth Pillai",
                "email": "siddharth.e2e@test.local",
                "phone": "+91 9811122334",
                "address": "Kochi, KL",
                "education_qualification": "B.Sc Statistics",
                "department": "Data Analytics",
                "source": "BEAT",
                "start_date": "2027-01-01",
                "assigned_mentor": e2e_mentor.id,
            },
            format="json",
        )
        self.assertEqual(i_create.status_code, 201)
        e2e_intern = User.objects.get(id=i_create.data["id"])
        periods = list(InternshipPeriod.objects.filter(intern=e2e_intern).order_by("period_number"))
        self.assertEqual(len(periods), 4)
        self.assertEqual(str(periods[0].start_date), "2027-01-01")
        self.assertEqual(str(periods[3].end_date), "2027-04-30")

        # Intern logs in with generated credentials and completes mandatory first-login password change
        temp_pwd = i_create.data["generated_credentials"]["temporary_password"]
        self.client.force_authenticate(user=None)
        login_res = self.client.post(
            "/api/auth/login/",
            {"email": "siddharth.e2e@test.local", "password": temp_pwd},
            format="json",
        )
        self.assertEqual(login_res.status_code, 200)
        self.assertTrue(login_res.data["must_change_password"])

        self.client.force_authenticate(user=e2e_intern)
        ch_res = self.client.post(
            "/api/auth/change-password/",
            {"old_password": temp_pwd, "new_password": "StrongE2EPassword#99"},
            format="json",
        )
        self.assertEqual(ch_res.status_code, 200)
        e2e_intern.refresh_from_db()
        self.assertFalse(e2e_intern.must_change_password)

        # --- WORKFLOW C: Delivery Loop (Project -> Assign -> Submit v1 -> Revise -> Submit v2 -> Extend -> Reminder -> Eval -> Attendance) ---
        self.client.force_authenticate(user=e2e_mentor)
        pdf_file = SimpleUploadedFile("p1_brief.pdf", b"%PDF-1.4\n%%EOF", content_type="application/pdf")
        p_res = self.client.post(
            "/api/mentor/projects/",
            {
                "title": "Period 1 Retail Analytics",
                "department": "Data Analytics",
                "duration_value": 2,
                "duration_unit": "WEEKS",
                "instructions": "Build cohort dashboard",
                "instruction_pdf": pdf_file,
            },
            format="multipart",
        )
        self.assertEqual(p_res.status_code, 201)
        a_res = self.client.post(
            "/api/mentor/assignments/",
            {
                "project": p_res.data["id"],
                "intern": e2e_intern.id,
                "internship_period": periods[0].id,
                "assigned_date": "2027-01-02",
                "due_date": "2027-01-16",
            },
            format="json",
        )
        self.assertEqual(a_res.status_code, 201)
        assign_id = a_res.data["id"]

        # Intern punches in, submits v1, requests extension
        self.client.force_authenticate(user=e2e_intern)
        self.assertEqual(self.client.post("/api/attendance/punch-in/", {}, format="json").status_code, 201)
        self.assertEqual(
            self.client.post(f"/api/intern/assignments/{assign_id}/submit/", {"submission_notes": "v1 draft"}, format="json").status_code,
            200,
        )
        ext_res = self.client.post(
            "/api/intern/extensions/",
            {"assignment": assign_id, "reason": "Add forecast tab", "requested_date": "2027-01-22"},
            format="json",
        )
        self.assertEqual(ext_res.status_code, 201)

        # Mentor approves extension, requests revision on v1, schedules presentation, adds dated note
        self.client.force_authenticate(user=e2e_mentor)
        self.assertEqual(
            self.client.post(
                f"/api/mentor/extensions/{ext_res.data['id']}/respond/",
                {"status": "APPROVED", "revised_due_date": "2027-01-22", "mentor_notes": "OK"},
                format="json",
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                f"/api/mentor/assignments/{assign_id}/evaluate/",
                {"score": 70, "evaluation_notes": "Include cohort table", "request_revision": True},
                format="json",
            ).status_code,
            200,
        )
        # 09:00 AM reminder fires for extended due date (2027-01-21 -> due 2027-01-22)
        rem_run = send_daily_deadline_reminders(reference_date=date(2027, 1, 21))
        self.assertEqual(rem_run["sent"], 1)

        # Intern submits v2 (append-only!) and punches out
        self.client.force_authenticate(user=e2e_intern)
        self.assertEqual(
            self.client.post(f"/api/intern/assignments/{assign_id}/submit/", {"submission_notes": "v2 with cohort table"}, format="json").status_code,
            200,
        )
        self.assertEqual(Submission.objects.filter(assignment_id=assign_id).count(), 2)
        self.assertEqual(self.client.post("/api/attendance/punch-out/", {}, format="json").status_code, 200)

        # Mentor evaluates v2 Completed (94/100)
        self.client.force_authenticate(user=e2e_mentor)
        self.assertEqual(
            self.client.post(
                f"/api/mentor/assignments/{assign_id}/evaluate/",
                {"score": 94, "evaluation_notes": "Outstanding!", "mark_completed": True},
                format="json",
            ).status_code,
            200,
        )

        # --- WORKFLOW D: BEAT 4 x 1-Month Completion -> FOUR Separate Approved Certificates ---
        cert_ids = []
        for period in periods:
            self.client.force_authenticate(user=e2e_mentor)
            c_res = self.client.post(f"/api/internship-periods/{period.id}/complete/", {}, format="json")
            self.assertEqual(c_res.status_code, 201)
            cert_ids.append(c_res.data["id"])

            self.client.force_authenticate(user=self.hr)
            a_cert = self.client.post(f"/api/hr/certificates/{c_res.data['id']}/approve/", {}, format="json")
            self.assertEqual(a_cert.status_code, 200)

        self.assertEqual(len(cert_ids), 4)
        self.assertEqual(Certificate.objects.filter(intern=e2e_intern, status="APPROVED").count(), 4)
        self.assertEqual(CertificateRequest.objects.filter(intern=e2e_intern, status="APPROVED").count(), 4)

        # Intern downloads all 4 distinct PDFs and verifies each has its own period title, dates, and unique ID
        self.client.force_authenticate(user=e2e_intern)
        my_certs = self.client.get("/api/intern/certificate/").data
        self.assertEqual(len(my_certs), 4)
        seen_numbers = set()
        for idx, (cert_row, period) in enumerate(zip(my_certs, periods), start=1):
            c_num = cert_row["certificate_number"]
            self.assertIn(f"-P{idx}-", c_num)
            self.assertNotIn(c_num, seen_numbers)
            seen_numbers.add(c_num)

            dl = self.client.get(f"/api/certificates/{cert_row['id']}/download/")
            self.assertEqual(dl.status_code, 200)
            self.assertIn(b"BEAT E2E INSTITUTE", dl.content)
            self.assertIn(b"Siddharth Pillai", dl.content)
            self.assertIn(f"Internship {idx}".encode(), dl.content)
            self.assertIn(str(period.start_date).encode(), dl.content)
            self.assertIn(str(period.end_date).encode(), dl.content)
            self.assertIn(c_num.encode(), dl.content)

        self.assertGreaterEqual(ActivityLog.objects.count(), 10)

    def test_phase10_pagination_and_n_plus_1_query_efficiency(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        from .models import Submission, Evaluation

        today = timezone.localdate(timezone.now())
        proj = Project.objects.create(created_by=self.mentor, title="Perf Test Project", instructions="Benchmark")
        for idx in range(8):
            assign = ProjectAssignment.objects.create(
                project=proj,
                intern=self.intern,
                mentor=self.mentor,
                assigned_date=today,
                due_date=today + timedelta(days=idx + 1),
                status=ProjectAssignmentStatus.SUBMITTED,
            )
            sub = Submission.objects.create(assignment=assign, submitted_by=self.intern, submission_notes=f"v1 #{idx}")
            Evaluation.objects.create(
                assignment=assign,
                submission=sub,
                evaluated_by=self.mentor,
                score=85,
                feedback="Good",
                decision=Evaluation.EvaluationDecision.COMPLETED,
            )

        # 1. Verify optional pagination activates when ?page= is passed
        self.client.force_authenticate(user=self.mentor)
        paged = self.client.get("/api/mentor/assignments/?page=1&page_size=3")
        self.assertEqual(paged.status_code, 200)
        self.assertEqual(paged.data["count"], 8)
        self.assertEqual(len(paged.data["results"]), 3)
        self.assertIsNotNone(paged.data["next"])

        # Backwards-compatible flat list when ?page= is omitted
        unpaged = self.client.get("/api/mentor/assignments/")
        self.assertEqual(unpaged.status_code, 200)
        self.assertEqual(len(unpaged.data), 8)

        # 2. N+1 Query Efficiency Check: 8 assignments with submissions & evaluations must run in bounded <= 12 queries
        with CaptureQueriesContext(connection) as ctx:
            res = self.client.get("/api/mentor/assignments/")
            self.assertEqual(res.status_code, 200)
        self.assertLessEqual(
            len(ctx), 12,
            f"N+1 regression detected: GET /api/mentor/assignments/ executed {len(ctx)} SQL queries!"
        )

    def test_manual_qa_checklist_edge_cases_validation(self):
        """
        Verifies strict QA edge cases from the Manual Test Checklist:
        - C-05: Weak password rejected with reason
        - C-09: Deactivated staff/user login blocked
        - MEN-T37: Past presentation date or invalid meeting link rejected
        - MEN-T48: Empty correction feedback rejected
        - INT-T10: Blank extension reason, past date, or date <= current due date rejected
        - INT-T17: Submission upload after assignment completion blocked
        """
        today = timezone.localdate(timezone.now())

        # C-05: Weak password rejected
        self.client.force_authenticate(user=self.intern)
        weak_short = self.client.post("/api/auth/change-password/", {"new_password": "abc"}, format="json")
        self.assertEqual(weak_short.status_code, 400)
        weak_digits = self.client.post("/api/auth/change-password/", {"new_password": "12345678"}, format="json")
        self.assertEqual(weak_digits.status_code, 400)
        weak_letters = self.client.post("/api/auth/change-password/", {"new_password": "abcdefgh"}, format="json")
        self.assertEqual(weak_letters.status_code, 400)

        # C-09: Deactivated user blocked from login
        deact_user = User.objects.create_user(
            username="deact_mentor", email="deact_mentor@test.local",
            password="StrongPass123", role=UserRole.MENTOR, is_active=False,
        )
        self.client.force_authenticate(user=None)
        deact_login = self.client.post(
            "/api/auth/login/",
            {"username": deact_user.email, "password": "StrongPass123"},
            format="json",
        )
        self.assertEqual(deact_login.status_code, 403)

        # Setup project & assignment
        proj = Project.objects.create(
            title="QA Edge Project",
            instructions="Verify all QA constraints.",
            tools_used=["Python"],
            created_by=self.mentor,
        )
        assignment = ProjectAssignment.objects.create(
            project=proj,
            intern=self.intern,
            mentor=self.mentor,
            assigned_date=today,
            due_date=today + timedelta(days=5),
            status=ProjectAssignmentStatus.SUBMITTED,
        )

        # MEN-T37: Past presentation date & bad link rejected
        self.client.force_authenticate(user=self.mentor)
        past_pres = self.client.post(
            "/api/mentor/presentations/",
            {
                "intern": self.intern.id,
                "project": proj.id,
                "presentation_date": str(today - timedelta(days=1)),
                "presentation_time": "10:00:00",
                "google_meet_link": "https://meet.google.com/valid-room",
            },
            format="json",
        )
        self.assertEqual(past_pres.status_code, 400)
        bad_link_pres = self.client.post(
            "/api/mentor/presentations/",
            {
                "intern": self.intern.id,
                "project": proj.id,
                "presentation_date": str(today + timedelta(days=2)),
                "presentation_time": "10:00:00",
                "google_meet_link": "not-a-valid-url",
            },
            format="json",
        )
        self.assertEqual(bad_link_pres.status_code, 400)

        # MEN-T48: Empty correction feedback rejected
        blank_rev = self.client.post(
            f"/api/mentor/assignments/{assignment.id}/evaluate/",
            {"request_revision": True, "evaluation_notes": "   "},
            format="json",
        )
        self.assertEqual(blank_rev.status_code, 400)

        # INT-T10: Invalid extension requests rejected (blank reason, past date, date <= due date)
        self.client.force_authenticate(user=self.intern)
        ext_blank = self.client.post(
            "/api/intern/extensions/",
            {"assignment": assignment.id, "reason": "  ", "requested_date": str(today + timedelta(days=10))},
            format="json",
        )
        self.assertEqual(ext_blank.status_code, 400)
        ext_past = self.client.post(
            "/api/intern/extensions/",
            {"assignment": assignment.id, "reason": "Need time", "requested_date": str(today - timedelta(days=1))},
            format="json",
        )
        self.assertEqual(ext_past.status_code, 400)
        ext_before_due = self.client.post(
            "/api/intern/extensions/",
            {"assignment": assignment.id, "reason": "Need time", "requested_date": str(today + timedelta(days=3))},
            format="json",
        )
        self.assertEqual(ext_before_due.status_code, 400)

        # INT-T17: Upload submission after completion blocked
        self.client.force_authenticate(user=self.mentor)
        done_res = self.client.post(
            f"/api/mentor/assignments/{assignment.id}/evaluate/",
            {"score": 95, "evaluation_notes": "Excellent work", "mark_completed": True},
            format="json",
        )
        self.assertEqual(done_res.status_code, 200)
        self.client.force_authenticate(user=self.intern)
        blocked_sub = self.client.post(
            f"/api/intern/assignments/{assignment.id}/submit/",
            {"submission_notes": "Trying to upload after completion"},
            format="json",
        )
        self.assertEqual(blocked_sub.status_code, 400)
















