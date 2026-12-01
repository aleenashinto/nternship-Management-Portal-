from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta, time
from portal.models import (
    User, UserRole, Project, ProjectDurationUnit, ProjectAssignment, ProjectAssignmentStatus,
    PresentationSchedule, Certificate, Notification,
    InternDepartment, SourceOption, InternshipStructure,
    InternProfile, Internship, MentorAssignment, Submission, Evaluation,
    MentorNote, CertificateTemplate, SiteSetting, ActivityLog
)
from portal.intern_import_service import (
    ensure_default_departments_and_programs,
    allocate_internship_periods_for_intern,
)


class Command(BaseCommand):
    help = (
        'Phase 0 idempotent seed script: seeds one user per role (Admin, HR, Mentor, Intern), '
        'six canonical departments, source options (Direct DatGUC, BEAT), InternshipStructure rows, '
        'SiteSetting(logo), CertificateTemplate, and sample project/assignment lifecycle data.'
    )

    def handle(self, *args, **options):
        self.stdout.write("Seeding Phase 0 foundation data...")

        # 0. Seed 6 Canonical Departments & InternshipStructure rows
        ensure_default_departments_and_programs()

        canonical_departments = [
            ('HR Analytics', 'HRA', 'Workforce analytics, attrition modeling, and HR KPI dashboards'),
            ('Data Analytics', 'DATA', 'Business intelligence, SQL, Python, Power BI, and visual storytelling'),
            ('Data Science', 'DS', 'Statistical modeling, machine learning, and predictive analytics'),
            ('Financial Analytics', 'FIN', 'Financial forecasting, portfolio risk, and revenue analytics'),
            ('Healthcare Analytics', 'HLTH', 'Clinical outcomes, patient cohort analytics, and healthcare BI'),
            ('Other', 'OTH', 'General cross-functional and interdisciplinary internship tracks'),
        ]
        dept_objs = {}
        for name, code, desc in canonical_departments:
            d_obj, _ = InternDepartment.objects.update_or_create(
                name=name,
                defaults={'code': code, 'description': desc, 'is_active': True}
            )
            dept_objs[name] = d_obj

        # 0b. Seed Canonical SourceOption rows
        source_options_seed = [
            ('Direct DatGUC', 'DIRECT_DATGUC', 'Direct DatGUC university/campus placement intake'),
            ('BEAT', 'BEAT', 'BEAT structured cohort intake (4×1-Month periods for Data Analytics)'),
        ]
        source_objs = {}
        for s_name, s_code, s_desc in source_options_seed:
            s_obj, _ = SourceOption.objects.update_or_create(
                name=s_name,
                defaults={'code': s_code, 'description': s_desc, 'is_active': True}
            )
            source_objs[s_name] = s_obj

        # 0c. Seed Canonical InternshipStructure rows
        structure_seed = [
            ('Data Analytics', 'BEAT', 4, 4, 'BEAT Data Analytics 4-Month structure (4 × 1-Month periods)'),
            ('Data Analytics', 'Direct DatGUC', 2, 2, 'Direct DatGUC Data Analytics 2-Month structure'),
            ('HR Analytics', 'ALL', 2, 2, 'HR Analytics 2-Month structure'),
            ('Data Science', 'ALL', 3, 3, 'Data Science 3-Month structure'),
            ('Financial Analytics', 'ALL', 2, 2, 'Financial Analytics 2-Month structure'),
            ('Healthcare Analytics', 'ALL', 2, 2, 'Healthcare Analytics 2-Month structure'),
            ('Other', 'ALL', 1, 1, 'General 1-Month internship structure'),
        ]
        for dept_name, src_name, months, num_proj, desc in structure_seed:
            InternshipStructure.objects.update_or_create(
                department=dept_name,
                source=src_name,
                defaults={
                    'total_duration_months': months,
                    'total_duration': f"{months} {'Month' if months == 1 else 'Months'}",
                    'number_of_projects': num_proj,
                    'description': desc,
                    'is_active': True,
                }
            )

        # 1. Admin User
        admin, _ = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@portal.example.com',
                'first_name': 'System',
                'last_name': 'Administrator',
                'role': UserRole.ADMIN,
                'is_staff': True,
                'is_superuser': True,
            }
        )
        admin.role = UserRole.ADMIN
        admin.set_password('admin123')
        admin.save()

        # 2. HR Manager User
        hr, _ = User.objects.get_or_create(
            username='hr_manager',
            defaults={
                'email': 'hr@portal.example.com',
                'first_name': 'Sarah',
                'last_name': 'Connor',
                'role': UserRole.HR,
                'phone': '+1 (555) 234-5678',
            }
        )
        hr.role = UserRole.HR
        hr.set_password('hr123')
        hr.save()

        # 3. Mentor User
        mentor, _ = User.objects.get_or_create(
            username='lead_mentor',
            defaults={
                'email': 'mentor@portal.example.com',
                'first_name': 'David',
                'last_name': 'Miller',
                'role': UserRole.MENTOR,
                'phone': '+1 (555) 345-6789',
                'work_start_time': time(9, 0),
                'work_end_time': time(17, 30),
            }
        )
        mentor.role = UserRole.MENTOR
        mentor.set_password('mentor123')
        mentor.save()

        # 4. Interns (Primary Intern: intern_emma in Data Analytics + BEAT -> 4 Months / 4 Periods)
        today = timezone.now().date()
        intern_emma, _ = User.objects.get_or_create(
            username='intern_emma',
            defaults={
                'email': 'emma.watson@example.com',
                'first_name': 'Emma',
                'last_name': 'Watson',
                'role': UserRole.INTERN,
                'phone': '+1 (555) 567-8901',
                'address': '12 Ocean Drive, Cambridge, MA',
                'college': 'Harvard University',
                'course_name': 'M.S. in Data Analytics',
                'course_code': 'DA01',
                'batch': 'Batch 2026-A',
                'education_qualification': 'M.S. in Data Analytics',
                'department': 'Data Analytics',
                'department_ref': dept_objs['Data Analytics'],
                'source': 'BEAT',
                'start_date': today - timedelta(days=30),
                'assigned_mentor': mentor,
                'hr_contact': hr,
                'is_active_intern': True,
            }
        )
        intern_emma.role = UserRole.INTERN
        intern_emma.department = 'Data Analytics'
        intern_emma.source = 'BEAT'
        intern_emma.assigned_mentor = mentor
        intern_emma.set_password('intern123')
        intern_emma.save()

        intern_john, _ = User.objects.get_or_create(
            username='intern_john',
            defaults={
                'email': 'john.doe@example.com',
                'first_name': 'John',
                'last_name': 'Doe',
                'role': UserRole.INTERN,
                'phone': '+1 (555) 456-7890',
                'phone2': '+1 (555) 456-7891',
                'address': '742 Evergreen Terrace, Springfield',
                'college': 'Stanford University',
                'course_name': 'B.S. in Data Science',
                'course_code': 'DS01',
                'batch': 'Batch 2026-A',
                'education_qualification': 'B.S. in Data Science',
                'department': 'Data Science',
                'department_ref': dept_objs['Data Science'],
                'source': 'Direct DatGUC',
                'start_date': today - timedelta(days=15),
                'assigned_mentor': mentor,
                'hr_contact': hr,
                'is_active_intern': True,
            }
        )
        intern_john.role = UserRole.INTERN
        intern_john.assigned_mentor = mentor
        intern_john.set_password('intern123')
        intern_john.save()

        intern_alex, _ = User.objects.get_or_create(
            username='intern_alex',
            defaults={
                'email': 'alex.smith@example.com',
                'first_name': 'Alex',
                'last_name': 'Smith',
                'role': UserRole.INTERN,
                'phone': '+1 (555) 678-9012',
                'address': '89 Silicon Blvd, San Jose, CA',
                'college': 'UC Berkeley',
                'course_name': 'Financial Analytics Track',
                'course_code': 'FIN01',
                'batch': 'Batch 2026-B',
                'education_qualification': 'B.Tech in Information Technology',
                'department': 'Financial Analytics',
                'department_ref': dept_objs['Financial Analytics'],
                'source': 'BEAT',
                'start_date': today - timedelta(days=10),
                'assigned_mentor': None,
                'hr_contact': hr,
                'is_active_intern': True,
            }
        )
        intern_alex.role = UserRole.INTERN
        intern_alex.set_password('intern123')
        intern_alex.save()

        # 5. Create InternProfile, Internship, InternshipPeriod, and MentorAssignment records
        beat_da_struct = InternshipStructure.objects.filter(department='Data Analytics', source='BEAT').first()
        for intr in [intern_emma, intern_john, intern_alex]:
            d_obj = dept_objs.get(intr.department, dept_objs['Data Analytics'])
            s_obj = source_objs.get(intr.source, source_objs['BEAT'])
            InternProfile.objects.update_or_create(
                user=intr,
                defaults={
                    'intern_code': intr.intern_code or f"INT-2026-{intr.id:04d}",
                    'department_ref': d_obj,
                    'source_option': s_obj,
                    'phone': intr.phone,
                    'phone2': intr.phone2,
                    'address': intr.address,
                    'college': intr.college,
                    'education_qualification': intr.education_qualification,
                    'course_name': intr.course_name,
                    'course_code': intr.course_code,
                    'batch': intr.batch,
                    'assigned_mentor': intr.assigned_mentor,
                    'hr_contact': hr,
                }
            )
            allocate_internship_periods_for_intern(intr)
            Internship.objects.update_or_create(
                intern=intr,
                defaults={
                    'structure': beat_da_struct if intr.department == 'Data Analytics' and intr.source == 'BEAT' else None,
                    'mentor': intr.assigned_mentor,
                    'department': intr.department,
                    'source': intr.source,
                    'start_date': intr.start_date or today,
                    'end_date': intr.end_date or (today + timedelta(days=120)),
                    'duration_months': 4 if (intr.department == 'Data Analytics' and intr.source == 'BEAT') else 3,
                    'status': Internship.InternshipStatus.ACTIVE,
                }
            )
            if intr.assigned_mentor:
                MentorAssignment.objects.get_or_create(
                    intern=intr,
                    mentor=intr.assigned_mentor,
                    is_primary=True,
                    defaults={'assigned_by': hr, 'active': True}
                )

        # 6. Projects (with duration_value and duration_unit)
        p1, _ = Project.objects.get_or_create(
            title="E-Commerce Customer Churn Prediction & Retention Analytics",
            defaults={
                'created_by': mentor,
                'department': 'Data Analytics',
                'duration_value': 1,
                'duration_unit': ProjectDurationUnit.MONTHS,
                'project_duration': '1 Month',
                'duration_months': 1,
                'tools_used': ['Python', 'SQL', 'Tableau', 'Excel'],
                'instructions': (
                    "1. Clean and preprocess customer transaction history.\n"
                    "2. Build a churn prediction classification model.\n"
                    "3. Identify top churn factors.\n"
                    "4. Build an interactive retention dashboard."
                ),
                'data_source_type': 'DATABASE',
                'data_source_description': 'PostgreSQL read replica: db.internship.local:5432/analytics_ecommerce',
            }
        )

        p2, _ = Project.objects.get_or_create(
            title="Financial Portfolio Risk & Monte Carlo Stress Testing",
            defaults={
                'created_by': mentor,
                'department': 'Data Analytics',
                'duration_value': 1,
                'duration_unit': ProjectDurationUnit.MONTHS,
                'project_duration': '1 Month',
                'duration_months': 1,
                'tools_used': ['Excel', 'Python', 'Power BI'],
                'instructions': (
                    "1. Fetch historical daily closing prices.\n"
                    "2. Calculate annualized volatility, Sharpe ratio, and Value at Risk.\n"
                    "3. Implement 10,000 iterations of Monte Carlo simulation."
                ),
                'data_source_type': 'API',
                'data_source_description': 'Yahoo Finance API / AlphaVantage endpoints.',
            }
        )

        # 7. ProjectAssignments, append-only Submissions, Evaluations, and MentorNotes
        a_emma_completed, _ = ProjectAssignment.objects.get_or_create(
            project=p2,
            intern=intern_emma,
            defaults={
                'mentor': mentor,
                'assigned_date': today - timedelta(days=20),
                'due_date': today - timedelta(days=5),
                'status': ProjectAssignmentStatus.COMPLETED,
                'score': 94.50,
                'evaluation_notes': 'Exceptional modeling logic and crisp presentation of simulation percentiles.',
                'evaluated_at': timezone.now() - timedelta(days=4),
                'submitted_at': timezone.now() - timedelta(days=6),
                'submission_notes': 'Completed Jupyter notebook and executive slides attached.',
            }
        )
        sub_v1, _ = Submission.objects.get_or_create(
            assignment=a_emma_completed,
            version=1,
            defaults={
                'submitted_by': intern_emma,
                'submission_notes': 'Completed Jupyter notebook and executive slides attached (v1).',
            }
        )
        Evaluation.objects.get_or_create(
            assignment=a_emma_completed,
            submission=sub_v1,
            defaults={
                'evaluated_by': mentor,
                'score': 94.50,
                'feedback': 'Exceptional modeling logic and crisp presentation of simulation percentiles.',
                'decision': Evaluation.EvaluationDecision.COMPLETED,
            }
        )
        MentorNote.objects.get_or_create(
            intern=intern_emma,
            mentor=mentor,
            note_date=today - timedelta(days=4),
            defaults={
                'assignment': a_emma_completed,
                'content': 'Emma demonstrated strong Python and Monte Carlo risk analysis skills during Period 1.',
            }
        )

        a_emma_submitted, _ = ProjectAssignment.objects.get_or_create(
            project=p1,
            intern=intern_emma,
            defaults={
                'mentor': mentor,
                'assigned_date': today - timedelta(days=14),
                'due_date': today + timedelta(days=2),
                'status': ProjectAssignmentStatus.SUBMITTED,
                'submitted_at': timezone.now() - timedelta(hours=6),
                'submission_notes': 'Model achieves 89% AUC-ROC. Tableau workbook packaged.',
            }
        )

        ProjectAssignment.objects.get_or_create(
            project=p1,
            intern=intern_john,
            defaults={
                'mentor': mentor,
                'assigned_date': today - timedelta(days=7),
                'due_date': today + timedelta(days=4),
                'status': ProjectAssignmentStatus.IN_PROGRESS,
            }
        )

        # 8. Presentation Schedule
        PresentationSchedule.objects.get_or_create(
            project=p1,
            intern=intern_emma,
            defaults={
                'mentor': mentor,
                'assignment': a_emma_submitted,
                'presentation_date': today + timedelta(days=1),
                'presentation_time': time(14, 0),
                'google_meet_link': 'https://meet.google.com/abc-intern-demo',
                'status': 'SCHEDULED',
                'notes': 'Final walkthrough of customer churn dashboard and findings.',
            }
        )

        # 9. CertificateTemplate & SiteSetting(logo)
        CertificateTemplate.objects.get_or_create(
            id=1,
            defaults={
                'organisation': 'Beat Education',
                'program_title': 'Data Analytics Internship Program',
                'body_text': 'has successfully completed the internship program',
                'signatory_name': 'Authorised Signatory',
                'signatory_title': 'Program Director',
                'accent_color': '#4B3A9B',
                'updated_by': admin,
            }
        )
        SiteSetting.objects.update_or_create(
            key='site_logo',
            defaults={
                'site_name': 'Beat Internship Portal',
                'logo': '/beat-logo.png',
                'dark_logo': '/beat-logo.png',
                'light_logo': '/beat-logo.png',
                'mobile_logo': '/beat-logo.png',
                'favicon': '/beat-logo.png',
                'updated_by': admin,
            }
        )

        # 10. Certificate Request awaiting HR approval
        Certificate.objects.get_or_create(
            intern=intern_emma,
            status='PENDING',
            defaults={'request_date': timezone.now() - timedelta(hours=2)}
        )

        # 11. Notifications & ActivityLog
        Notification.objects.get_or_create(
            recipient=intern_emma,
            title="Project Evaluation Completed",
            defaults={
                'event_id': f"seed:eval:{a_emma_completed.id}",
                'message': "Your mentor evaluated 'Financial Portfolio Risk & Monte Carlo Stress Testing'. Score: 94.5/100.",
                'notification_type': 'EVALUATION',
                'link': '/intern/projects',
                'is_read': False,
            }
        )
        Notification.objects.get_or_create(
            recipient=hr,
            title="New Certificate Request",
            defaults={
                'event_id': f"seed:cert:{intern_emma.id}",
                'message': "Emma Watson has completed internship milestones and requested certificate approval.",
                'notification_type': 'CERTIFICATE_STATUS',
                'link': '/hr/certificates',
                'is_read': False,
            }
        )
        ActivityLog.objects.get_or_create(
            action='DATABASE_SEEDED',
            entity_type='System',
            entity_id='phase0',
            defaults={
                'actor': admin,
                'actor_username': admin.username,
                'actor_role': UserRole.ADMIN,
                'metadata': {
                    'departments': 6,
                    'sources': 2,
                    'structures': InternshipStructure.objects.count(),
                },
            }
        )

        self.stdout.write(self.style.SUCCESS("Phase 0 foundation data seeded successfully!"))
        self.stdout.write("  Admin:      admin / admin123")
        self.stdout.write("  HR Manager: hr_manager / hr123")
        self.stdout.write("  Mentor:     lead_mentor / mentor123")
        self.stdout.write("  Intern 1:   intern_emma / intern123 (Data Analytics + BEAT -> 4 Periods)")
        self.stdout.write("  Intern 2:   intern_john / intern123 (Data Science + Direct DatGUC)")
        self.stdout.write("  Intern 3:   intern_alex / intern123 (Financial Analytics + BEAT)")
