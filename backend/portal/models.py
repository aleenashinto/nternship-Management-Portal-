from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
import uuid

class UserRole(models.TextChoices):
    ADMIN = 'ADMIN', 'Admin'
    HR = 'HR', 'HR Manager'
    MENTOR = 'MENTOR', 'Mentor (Team Lead)'
    INTERN = 'INTERN', 'Intern'


class InternStatusChoices(models.TextChoices):
    ACTIVE = 'Active', 'Active'
    INACTIVE = 'Inactive', 'Inactive'
    APPLIED = 'Applied', 'Applied'
    SELECTED = 'Selected', 'Selected'
    ONBOARDING = 'Onboarding', 'Onboarding'
    COMPLETED = 'Completed', 'Completed'
    TERMINATED = 'Terminated', 'Terminated'


class InternDepartment(models.Model):
    name = models.CharField(max_length=120, unique=True, default='')
    code = models.CharField(max_length=30, blank=True, default='')
    description = models.TextField(blank=True, default='')
    head_of_department = models.CharField(max_length=120, blank=True, default='')
    head_mentor = models.ForeignKey(
        'User',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='headed_departments'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class InternshipProgram(models.Model):
    title = models.CharField(max_length=180, unique=True, default='')
    code = models.CharField(max_length=40, blank=True, default='')
    department = models.CharField(max_length=120, default='Data Analytics')
    department_ref = models.ForeignKey(
        InternDepartment,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='programs'
    )
    duration_weeks = models.PositiveIntegerField(default=12)
    description = models.TextField(blank=True, default='')
    skills_covered = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return f"{self.title} ({self.duration_weeks} weeks)"


class User(AbstractUser):
    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.INTERN,
        help_text="Role determining access privileges"
    )
    intern_code = models.CharField(max_length=40, blank=True, default='')
    phone = models.CharField(max_length=30, blank=True, default='')
    phone2 = models.CharField(max_length=30, blank=True, default='')
    gender = models.CharField(max_length=30, blank=True, default='')
    college = models.CharField(max_length=255, blank=True, default='')
    course = models.CharField(max_length=255, blank=True, default='')
    course_name = models.CharField(max_length=255, blank=True, default='')
    course_code = models.CharField(max_length=50, blank=True, default='')
    batch = models.CharField(max_length=100, blank=True, default='')
    joining_date = models.DateField(null=True, blank=True)
    must_change_password = models.BooleanField(default=False)
    department = models.CharField(max_length=120, blank=True, default='Data Analytics')
    department_ref = models.ForeignKey(
        InternDepartment,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='interns'
    )
    program = models.ForeignKey(
        InternshipProgram,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='interns'
    )
    program_name = models.CharField(max_length=150, blank=True, default='')
    internship_role = models.CharField(max_length=150, blank=True, default='Data Analytics Intern')
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    duration = models.CharField(max_length=80, blank=True, default='')
    internship_duration = models.CharField(max_length=100, blank=True, default='')
    address = models.TextField(blank=True, default='')
    education_qualification = models.CharField(max_length=255, blank=True, default='')
    source = models.CharField(max_length=100, blank=True, default='Direct')
    work_start_time = models.TimeField(null=True, blank=True)
    work_end_time = models.TimeField(null=True, blank=True)
    assigned_mentor = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='assigned_interns',
        limit_choices_to={'role': UserRole.MENTOR}
    )
    hr_contact = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='hr_managed_interns'
    )
    intern_status = models.CharField(
        max_length=30,
        choices=InternStatusChoices.choices,
        default=InternStatusChoices.ACTIVE
    )
    profile_photo = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_user_records'
    )
    updated_at = models.DateTimeField(auto_now=True, null=True)
    is_active_intern = models.BooleanField(default=True)

    @property
    def department_name(self):
        if self.department_ref:
            return self.department_ref.name
        return self.department

    @department_name.setter
    def department_name(self, val):
        if val:
            self.department = val

    def save(self, *args, **kwargs):
        if self.course_name and not self.course:
            self.course = self.course_name
        elif self.course and not self.course_name:
            self.course_name = self.course
        if self.course and not self.education_qualification:
            self.education_qualification = self.course
        elif self.education_qualification and not self.course:
            self.course = self.education_qualification
            if not self.course_name:
                self.course_name = self.education_qualification
        if self.joining_date and not self.start_date:
            self.start_date = self.joining_date
        elif self.start_date and not self.joining_date:
            self.joining_date = self.start_date
        if self.department_ref and not self.department:
            self.department = self.department_ref.name
        if self.program and not self.program_name:
            self.program_name = self.program.title
        if self.role == UserRole.INTERN and (self.department or '').strip().lower() == 'data analytics' and (self.source or '').strip().upper() == 'BEAT':
            self.duration = '4 Months'
            self.internship_duration = '4 Months'
        elif self.duration and not self.internship_duration:
            self.internship_duration = self.duration
        elif self.internship_duration and not self.duration:
            self.duration = self.internship_duration
        if self.start_date and self.end_date and not self.internship_duration:
            try:
                days = (self.end_date - self.start_date).days
                if days >= 0:
                    weeks = max(1, round(days / 7))
                    calc = f"{weeks} weeks ({days} days)"
                    self.internship_duration = calc
                    self.duration = calc
            except Exception:
                pass
        if self.intern_status in ['Inactive', 'Terminated', 'Completed']:
            self.is_active_intern = False
        elif self.intern_status in ['Active', 'Onboarding', 'Selected', 'Applied']:
            self.is_active_intern = True
        super().save(*args, **kwargs)
        if self.role == UserRole.INTERN and not self.intern_code:
            code = f"INT-{timezone.now().year}-{self.id:04d}"
            self.intern_code = code
            User.objects.filter(pk=self.pk).update(intern_code=code)

    @property
    def assigned_intern_count(self):
        if self.role == UserRole.MENTOR:
            return self.assigned_interns.count()
        return 0

    def __str__(self):
        full_name = f"{self.first_name} {self.last_name}".strip()
        return full_name if full_name else self.username


class ProjectDurationUnit(models.TextChoices):
    MONTHS = 'MONTHS', 'Months'
    WEEKS = 'WEEKS', 'Weeks'
    DAYS = 'DAYS', 'Days'


class Project(models.Model):
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='created_projects',
    )
    title = models.CharField(max_length=255)
    department = models.CharField(max_length=120, default='Data Analytics')
    duration_value = models.PositiveIntegerField(default=1)
    duration_unit = models.CharField(
        max_length=20,
        choices=ProjectDurationUnit.choices,
        default=ProjectDurationUnit.MONTHS
    )
    project_duration = models.CharField(max_length=60, default='1 Month')
    duration_months = models.PositiveIntegerField(default=1)
    tools_used = models.JSONField(
        default=list,
        help_text="List of tools, e.g. Excel, SQL, Power BI, Tableau, Python, Other"
    )
    instructions = models.TextField(help_text="Project description and guidelines")
    instruction_pdf = models.FileField(
        upload_to='project_instructions/',
        null=True,
        blank=True,
        help_text="Optional instruction PDF document"
    )
    data_source_type = models.CharField(
        max_length=50,
        default='FILE',
        choices=[
            ('FILE', 'File Upload / Dataset'),
            ('TEXT', 'Text Description'),
            ('API', 'API Endpoint'),
            ('DATABASE', 'Database / SQL Query'),
        ]
    )
    data_source_description = models.TextField(
        blank=True,
        default='',
        help_text="Text descriptions, API URLs, or database connection info"
    )
    data_source_file = models.FileField(
        upload_to='project_datasets/',
        null=True,
        blank=True,
        help_text="Dataset or supporting data file"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if self.duration_value and self.duration_unit:
            unit_label = {
                'MONTHS': 'Month' if self.duration_value == 1 else 'Months',
                'WEEKS': 'Week' if self.duration_value == 1 else 'Weeks',
                'DAYS': 'Day' if self.duration_value == 1 else 'Days',
            }.get(self.duration_unit, 'Months')
            if not self.project_duration:
                self.project_duration = f"{self.duration_value} {unit_label}"
            if self.duration_unit == 'MONTHS':
                self.duration_months = self.duration_value
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class ProjectAssignmentStatus(models.TextChoices):
    ASSIGNED = 'ASSIGNED', 'Assigned'
    IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
    SUBMITTED = 'SUBMITTED', 'Submitted'
    UNDER_REVIEW = 'UNDER_REVIEW', 'Under Review'
    REVISION_REQUIRED = 'REVISION_REQUIRED', 'Revision Required'
    RESUBMITTED = 'RESUBMITTED', 'Resubmitted'
    COMPLETED = 'COMPLETED', 'Completed'
    OVERDUE = 'OVERDUE', 'Overdue'


class ProjectAssignment(models.Model):
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='assignments'
    )
    intern = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='project_assignments',
        limit_choices_to={'role': UserRole.INTERN}
    )
    mentor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='mentor_assignments',
        limit_choices_to={'role': UserRole.MENTOR}
    )
    internship_period = models.ForeignKey(
        'InternshipPeriod',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='project_assignments'
    )
    assigned_date = models.DateField(default=timezone.now)
    due_date = models.DateField()
    status = models.CharField(
        max_length=30,
        choices=ProjectAssignmentStatus.choices,
        default=ProjectAssignmentStatus.ASSIGNED
    )
    submission_file = models.FileField(
        upload_to='project_submissions/',
        null=True,
        blank=True
    )
    submission_notes = models.TextField(blank=True, default='')
    submitted_at = models.DateTimeField(null=True, blank=True)
    score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Score out of 100"
    )
    evaluation_notes = models.TextField(blank=True, default='')
    evaluated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-assigned_date', '-id']
        indexes = [
            models.Index(fields=['intern', 'status'], name='idx_assign_intern_status'),
            models.Index(fields=['mentor', 'status'], name='idx_assign_mentor_status'),
            models.Index(fields=['due_date', 'status'], name='idx_assign_due_status'),
        ]

    def update_overdue_status(self):
        if self.status not in [
            ProjectAssignmentStatus.COMPLETED,
            ProjectAssignmentStatus.SUBMITTED,
            ProjectAssignmentStatus.UNDER_REVIEW
        ]:
            if self.due_date < timezone.now().date():
                if self.status != ProjectAssignmentStatus.OVERDUE:
                    self.status = ProjectAssignmentStatus.OVERDUE
                    self.save(update_fields=['status', 'updated_at'])

    def __str__(self):
        return f"{self.project.title} -> {self.intern.username} ({self.status})"


class ExtensionRequest(models.Model):
    class RequestStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'

    assignment = models.ForeignKey(
        ProjectAssignment,
        on_delete=models.CASCADE,
        related_name='extension_requests'
    )
    intern = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='extension_requests'
    )
    reason = models.TextField()
    requested_date = models.DateField()
    status = models.CharField(
        max_length=25,
        choices=RequestStatus.choices,
        default=RequestStatus.PENDING
    )
    mentor_notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Extension for {self.assignment} -> {self.status}"


class PresentationSchedule(models.Model):
    class PresentationStatus(models.TextChoices):
        SCHEDULED = 'SCHEDULED', 'Scheduled'
        RESCHEDULED = 'RESCHEDULED', 'Rescheduled'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='presentations'
    )
    assignment = models.ForeignKey(
        ProjectAssignment,
        on_delete=models.CASCADE,
        related_name='presentations',
        null=True,
        blank=True
    )
    intern = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='presentations',
        limit_choices_to={'role': UserRole.INTERN}
    )
    mentor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='mentor_presentations',
        limit_choices_to={'role': UserRole.MENTOR}
    )
    presentation_date = models.DateField()
    presentation_time = models.TimeField()
    google_meet_link = models.URLField(max_length=500)
    status = models.CharField(
        max_length=20,
        choices=PresentationStatus.choices,
        default=PresentationStatus.SCHEDULED
    )
    notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['presentation_date', 'presentation_time']

    def __str__(self):
        return f"{self.project.title} - {self.intern.username} @ {self.presentation_date} {self.presentation_time}"


class Certificate(models.Model):
    class CertStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending Approval'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'

    intern = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='certificates'
    )
    internship_period = models.ForeignKey(
        'InternshipPeriod',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='certificates'
    )
    completed_by_mentor = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='mentor_completed_certificates'
    )
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    completion_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=CertStatus.choices,
        default=CertStatus.PENDING
    )
    certificate_number = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True
    )
    certificate_file = models.FileField(
        upload_to='certificates/',
        null=True,
        blank=True
    )
    rejection_reason = models.TextField(blank=True, default='')
    approved_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='approved_certificates'
    )
    request_date = models.DateTimeField(auto_now_add=True)
    approval_date = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-request_date']
        indexes = [
            models.Index(fields=['intern', 'status'], name='idx_cert_intern_status'),
            models.Index(fields=['status', 'request_date'], name='idx_cert_status_reqdate'),
        ]

    def __str__(self):
        return f"Certificate {self.certificate_number or 'PENDING'} for {self.intern.username}"


class Notification(models.Model):
    event_id = models.CharField(max_length=150, blank=True, default='', db_index=True)
    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    title = models.CharField(max_length=255)
    message = models.TextField()
    notification_type = models.CharField(max_length=50, default='GENERAL')
    is_read = models.BooleanField(default=False)
    link = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read', 'created_at'], name='idx_notif_recip_read_ts'),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['event_id', 'recipient'],
                condition=~models.Q(event_id=''),
                name='unique_event_recipient_notification',
            )
        ]

    def __str__(self):
        return f"[{'READ' if self.is_read else 'UNREAD'}] {self.recipient.username}: {self.title}"


class WebsiteBranding(models.Model):
    site_name = models.CharField(max_length=120, default='Beat Internship Portal')
    primary_logo = models.TextField(blank=True, default='/beat-logo.png')
    dark_logo = models.TextField(blank=True, default='/beat-logo.png')
    light_logo = models.TextField(blank=True, default='/beat-logo.png')
    mobile_logo = models.TextField(blank=True, default='/beat-logo.png')
    favicon = models.TextField(blank=True, default='/beat-logo.png')
    updated_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Branding: {self.site_name}"


class WebsiteTheme(models.Model):
    theme_name = models.CharField(max_length=100, default='Beat Brand Indigo')
    primary_color = models.CharField(max_length=20, default='#4C3D9F')
    secondary_color = models.CharField(max_length=20, default='#3B2E82')
    accent_color = models.CharField(max_length=20, default='#7F74BA')
    background_color = models.CharField(max_length=20, default='#F6F5FC')
    surface_color = models.CharField(max_length=20, default='#FFFFFF')
    text_color = models.CharField(max_length=20, default='#1A1536')
    secondary_text_color = models.CharField(max_length=20, default='#4A436B')
    border_color = models.CharField(max_length=20, default='#D7D3E9')
    header_color = models.CharField(max_length=20, default='#FFFFFF')
    sidebar_color = models.CharField(max_length=20, default='#FFFFFF')
    button_color = models.CharField(max_length=20, default='#4C3D9F')
    link_color = models.CharField(max_length=20, default='#4C3D9F')
    font_family = models.CharField(max_length=100, default='Sora')
    heading_font = models.CharField(max_length=100, default='Sora')
    body_font = models.CharField(max_length=100, default='Sora')
    base_font_size = models.CharField(max_length=20, default='16px')
    heading_weight = models.CharField(max_length=20, default='700')
    body_weight = models.CharField(max_length=20, default='400')
    border_radius = models.CharField(max_length=20, default='16px')
    button_radius = models.CharField(max_length=20, default='12px')
    input_radius = models.CharField(max_length=20, default='12px')
    container_spacing = models.CharField(max_length=20, default='24px')
    button_style = models.CharField(max_length=30, default='solid')
    shadow_intensity = models.CharField(max_length=30, default='medium')
    sidebar_width = models.CharField(max_length=20, default='256px')
    color_mode = models.CharField(max_length=20, default='light')  # light | dark | system
    is_active = models.BooleanField(default=True)
    is_draft = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Theme: {self.theme_name} ({'Draft' if self.is_draft else 'Published'})"


class ImportHistory(models.Model):
    file_name = models.CharField(max_length=255)
    file_type = models.CharField(max_length=20, default='CSV')
    total_records = models.PositiveIntegerField(default=0)
    successful_records = models.PositiveIntegerField(default=0)
    failed_records = models.PositiveIntegerField(default=0)
    skipped_records = models.PositiveIntegerField(default=0)
    updated_records = models.PositiveIntegerField(default=0)
    import_status = models.CharField(max_length=30, default='COMPLETED')
    error_details = models.JSONField(default=list, blank=True)
    imported_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='import_histories'
    )
    imported_by_name = models.CharField(max_length=150, blank=True, default='')
    imported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'import_history'
        ordering = ['-imported_at']

    def __str__(self):
        return f"{self.file_name} ({self.successful_records}/{self.total_records}) at {self.imported_at}"


class StaffAttendance(models.Model):
    class AttendanceStatus(models.TextChoices):
        PRESENT = 'Present', 'Present'
        LATE = 'Late', 'Late'
        HALF_DAY = 'Half Day', 'Half Day'
        ABSENT = 'Absent', 'Absent'
        MISSED_PUNCH_OUT = 'Missed Punch Out', 'Missed Punch Out'

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='attendance_records'
    )
    employee_name = models.CharField(max_length=150, blank=True, default='')
    employee_code = models.CharField(max_length=50, blank=True, default='')
    role = models.CharField(max_length=20, choices=UserRole.choices, default=UserRole.INTERN)
    date = models.DateField(default=timezone.now)
    punch_in_time = models.DateTimeField()
    punch_out_time = models.DateTimeField(null=True, blank=True)
    total_working_hours = models.DecimalField(max_digits=6, decimal_places=2, default=0.00)
    working_hours_display = models.CharField(max_length=60, blank=True, default='In Progress')
    status = models.CharField(
        max_length=25,
        choices=AttendanceStatus.choices,
        default=AttendanceStatus.PRESENT
    )
    notes = models.TextField(blank=True, default='')
    is_flagged_missing_punch_out = models.BooleanField(default=False)
    auto_closed = models.BooleanField(default=False)
    is_manually_corrected = models.BooleanField(default=False)
    correction_reason = models.TextField(blank=True, default='')
    corrected_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='corrected_attendance_records'
    )
    corrected_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'staff_attendance'
        ordering = ['-date', '-punch_in_time']
        indexes = [
            models.Index(fields=['user', 'date']),
            models.Index(fields=['date', 'role']),
        ]

    def calculate_working_hours(self):
        if self.punch_in_time and self.punch_out_time:
            diff_seconds = max(0.0, (self.punch_out_time - self.punch_in_time).total_seconds())
            hours_decimal = round(diff_seconds / 3600.0, 2)
            self.total_working_hours = hours_decimal
            hrs = int(diff_seconds // 3600)
            mins = int((diff_seconds % 3600) // 60)
            secs = int(diff_seconds % 60)
            if hrs > 0:
                self.working_hours_display = f"{hrs}h {mins}m"
            elif mins > 0:
                self.working_hours_display = f"{mins}m {secs}s"
            else:
                self.working_hours_display = f"{secs}s"
        else:
            self.working_hours_display = 'Active Session'

    def save(self, *args, **kwargs):
        if not self.employee_name and self.user_id:
            self.employee_name = f"{self.user.first_name} {self.user.last_name}".strip() or self.user.username
        if not self.employee_code and self.user_id:
            if self.user.intern_code:
                self.employee_code = self.user.intern_code
            else:
                prefix = 'HR' if self.user.role == UserRole.HR else ('MNT' if self.user.role == UserRole.MENTOR else ('ADM' if self.user.role == UserRole.ADMIN else 'INT'))
                self.employee_code = f"{prefix}-{self.user.id:04d}"
        if not self.role and self.user_id:
            self.role = self.user.role
        self.calculate_working_hours()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.employee_name} ({self.role}) - {self.date} [{self.status}]"


class InternshipStructure(models.Model):
    DEPARTMENT_CHOICES = [
        ('HR Analytics', 'HR Analytics'),
        ('Data Analytics', 'Data Analytics'),
        ('Data Science', 'Data Science'),
        ('Financial Analytics', 'Financial Analytics'),
        ('Healthcare Analytics', 'Healthcare Analytics'),
        ('Other', 'Other'),
    ]

    department = models.CharField(max_length=120, choices=DEPARTMENT_CHOICES, default='Data Analytics')
    source = models.CharField(max_length=100, blank=True, default='ALL')
    total_duration_months = models.PositiveIntegerField(default=1)
    total_duration = models.CharField(max_length=60, default='1 Month')
    number_of_projects = models.PositiveIntegerField(default=1)
    description = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'internship_structure'
        ordering = ['department', 'source']
        constraints = [
            models.UniqueConstraint(
                fields=['department', 'source'],
                name='unique_department_source_structure'
            )
        ]

    def save(self, *args, **kwargs):
        if self.total_duration_months:
            unit = 'Month' if self.total_duration_months == 1 else 'Months'
            self.total_duration = f"{self.total_duration_months} {unit}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.department} ({self.source}) - {self.total_duration} / {self.number_of_projects} Projects"


class InternshipPeriod(models.Model):
    class PeriodStatus(models.TextChoices):
        NOT_STARTED = 'Not Started', 'Not Started'
        ONGOING = 'Ongoing', 'Ongoing'
        UNDER_REVIEW = 'Under Review', 'Under Review'
        COMPLETED = 'Completed', 'Completed'
        CERTIFICATE_PENDING = 'Certificate Pending', 'Certificate Pending'
        CERTIFICATE_APPROVED = 'Certificate Approved', 'Certificate Approved'
        CERTIFICATE_REJECTED = 'Certificate Rejected', 'Certificate Rejected'
        ON_HOLD = 'On Hold', 'On Hold'

    intern = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='internship_periods',
        limit_choices_to={'role': UserRole.INTERN}
    )
    structure = models.ForeignKey(
        InternshipStructure,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='allocated_periods'
    )
    department = models.CharField(max_length=120, default='Data Analytics')
    source = models.CharField(max_length=100, default='BEAT')
    period_number = models.PositiveIntegerField(default=1)
    period_title = models.CharField(max_length=100, default='Internship 1')
    start_date = models.DateField()
    end_date = models.DateField()
    duration = models.CharField(max_length=60, default='1 Month')
    assigned_project = models.ForeignKey(
        Project,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='period_allocations'
    )
    assigned_mentor = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='mentored_periods',
        limit_choices_to={'role': UserRole.MENTOR}
    )
    status = models.CharField(
        max_length=30,
        choices=PeriodStatus.choices,
        default=PeriodStatus.NOT_STARTED
    )
    completion_date = models.DateField(null=True, blank=True)
    completed_by_mentor = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='mentor_completed_periods'
    )
    progress_percentage = models.PositiveIntegerField(default=0)
    evaluation_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    evaluation_feedback = models.TextField(blank=True, default='')
    override_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='overridden_internship_periods'
    )
    override_reason = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'internship_periods'
        ordering = ['intern_id', 'period_number']
        constraints = [
            models.UniqueConstraint(
                fields=['intern', 'period_number'],
                name='unique_intern_period_number'
            )
        ]

    def __str__(self):
        return f"{self.intern.username} - {self.period_title} ({self.start_date} to {self.end_date}) [{self.status}]"


# --- Phase 0 Canonical Domain Models & Aliases ---

Department = InternDepartment
Presentation = PresentationSchedule
AttendanceRecord = StaffAttendance


class SourceOption(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'source_options'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class InternProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='intern_profile'
    )
    intern_code = models.CharField(max_length=40, unique=True)
    department_ref = models.ForeignKey(
        InternDepartment,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='intern_profiles'
    )
    source_option = models.ForeignKey(
        SourceOption,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='intern_profiles'
    )
    phone = models.CharField(max_length=30, blank=True, default='')
    phone2 = models.CharField(max_length=30, blank=True, default='')
    address = models.TextField(blank=True, default='')
    college = models.CharField(max_length=255, blank=True, default='')
    education_qualification = models.CharField(max_length=255, blank=True, default='')
    course_name = models.CharField(max_length=255, blank=True, default='')
    course_code = models.CharField(max_length=50, blank=True, default='')
    batch = models.CharField(max_length=100, blank=True, default='')
    assigned_mentor = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='mentored_intern_profiles',
        limit_choices_to={'role': UserRole.MENTOR}
    )
    hr_contact = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='hr_intern_profiles'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'intern_profiles'
        ordering = ['-created_at']

    def __str__(self):
        return f"InternProfile({self.intern_code}: {self.user.username})"


class Internship(models.Model):
    """
    Rule 3 & Rule 4:
    - Internship start_date and end_date live on Internship, never on Project.
    - Internship completion is independent of project completion; only a Mentor completes it.
    """
    class InternshipStatus(models.TextChoices):
        NOT_STARTED = 'NOT_STARTED', 'Not Started'
        ACTIVE = 'ACTIVE', 'Active / Ongoing'
        COMPLETED = 'COMPLETED', 'Completed by Mentor'
        CERTIFICATE_PENDING = 'CERTIFICATE_PENDING', 'Certificate Pending HR Approval'
        CERTIFICATE_APPROVED = 'CERTIFICATE_APPROVED', 'Certificate Approved'
        CERTIFICATE_REJECTED = 'CERTIFICATE_REJECTED', 'Certificate Rejected'
        TERMINATED = 'TERMINATED', 'Terminated'

    intern = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='internship_record',
        limit_choices_to={'role': UserRole.INTERN}
    )
    structure = models.ForeignKey(
        InternshipStructure,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='internships'
    )
    mentor = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='supervised_internships',
        limit_choices_to={'role': UserRole.MENTOR}
    )
    department = models.CharField(max_length=120, default='Data Analytics')
    source = models.CharField(max_length=100, default='BEAT')
    start_date = models.DateField(default=timezone.now)
    end_date = models.DateField(null=True, blank=True)
    duration_months = models.PositiveIntegerField(default=4)
    status = models.CharField(
        max_length=30,
        choices=InternshipStatus.choices,
        default=InternshipStatus.ACTIVE
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    completed_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='completed_internships'
    )
    completion_remarks = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'internships'
        ordering = ['-start_date', '-id']

    def __str__(self):
        return f"Internship({self.intern.username}: {self.start_date} -> {self.end_date} [{self.status}])"


class MentorAssignment(models.Model):
    intern = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='mentor_assignment_records',
        limit_choices_to={'role': UserRole.INTERN}
    )
    mentor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='received_mentor_assignments',
        limit_choices_to={'role': UserRole.MENTOR}
    )
    owner_mentor = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='granted_cross_mentor_assignments',
        limit_choices_to={'role': UserRole.MENTOR}
    )
    assigned_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='authored_mentor_assignments'
    )
    is_primary = models.BooleanField(default=True)
    is_cross_mentor_grant = models.BooleanField(default=False)
    active = models.BooleanField(default=True)
    notes = models.TextField(blank=True, default='')
    assigned_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'mentor_assignments'
        ordering = ['-assigned_at']

    def __str__(self):
        if self.is_cross_mentor_grant and self.owner_mentor:
            return f"CrossMentorGrant({self.owner_mentor.username} -> {self.mentor.username})"
        return f"MentorAssignment({self.mentor.username} -> {self.intern.username if self.intern else 'N/A'})"


class Submission(models.Model):
    """
    Rule 2: Submissions are strictly append-only; never overwrite prior versions.
    """
    assignment = models.ForeignKey(
        ProjectAssignment,
        on_delete=models.CASCADE,
        related_name='submissions'
    )
    submitted_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='project_submissions'
    )
    version = models.PositiveIntegerField(default=1)
    submission_file = models.FileField(
        upload_to='project_submissions/',
        null=True,
        blank=True
    )
    submission_link = models.URLField(max_length=500, blank=True, default='')
    submission_notes = models.TextField(blank=True, default='')
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'project_submissions'
        ordering = ['assignment_id', '-version']
        constraints = [
            models.UniqueConstraint(
                fields=['assignment', 'version'],
                name='unique_assignment_submission_version'
            )
        ]

    def save(self, *args, **kwargs):
        if not self.pk and (not self.version or Submission.objects.filter(assignment=self.assignment, version=self.version).exists()):
            last_sub = Submission.objects.filter(assignment=self.assignment).order_by('-version').first()
            self.version = (last_sub.version + 1) if last_sub else 1
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Submission({self.assignment_id} v{self.version} by {self.submitted_by.username})"


class Evaluation(models.Model):
    class EvaluationDecision(models.TextChoices):
        COMPLETED = 'COMPLETED', 'Approved & Completed'
        REVISION_REQUIRED = 'REVISION_REQUIRED', 'Revision Required'

    assignment = models.ForeignKey(
        ProjectAssignment,
        on_delete=models.CASCADE,
        related_name='evaluations'
    )
    submission = models.ForeignKey(
        Submission,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='evaluations'
    )
    evaluated_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='conducted_evaluations'
    )
    score = models.DecimalField(max_digits=5, decimal_places=2)
    feedback = models.TextField(blank=True, default='')
    decision = models.CharField(
        max_length=30,
        choices=EvaluationDecision.choices,
        default=EvaluationDecision.COMPLETED
    )
    evaluated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'project_evaluations'
        ordering = ['-evaluated_at']

    def __str__(self):
        return f"Evaluation({self.assignment_id}: {self.score}/100 [{self.decision}])"


class MentorNote(models.Model):
    """
    Rule 6: Mentor notes are individual dated records; never overwritten.
    """
    intern = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='mentor_notes',
        limit_choices_to={'role': UserRole.INTERN}
    )
    mentor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='authored_mentor_notes',
        limit_choices_to={'role': UserRole.MENTOR}
    )
    internship = models.ForeignKey(
        Internship,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='mentor_notes'
    )
    assignment = models.ForeignKey(
        ProjectAssignment,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='mentor_notes'
    )
    note_date = models.DateField(default=timezone.now)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'mentor_notes'
        ordering = ['-note_date', '-created_at']

    def __str__(self):
        return f"MentorNote({self.mentor.username} -> {self.intern.username} on {self.note_date})"


class CertificateTemplate(models.Model):
    organisation = models.CharField(max_length=180, default='Beat Education')
    program_title = models.CharField(max_length=200, default='Data Analytics Internship Program')
    body_text = models.TextField(default='has successfully completed the internship program')
    signatory_name = models.CharField(max_length=150, default='Authorised Signatory')
    signatory_title = models.CharField(max_length=150, default='Program Director')
    accent_color = models.CharField(max_length=25, default='#4C3D9F')
    updated_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='updated_certificate_templates'
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'certificate_templates'

    def __str__(self):
        return f"CertificateTemplate({self.organisation} - {self.program_title})"


class CertificateRequest(models.Model):
    """
    Rule 5: Certificate request is auto-created only after Mentor internship completion;
    unique per internship or per 1-month BEAT period (no duplicates).
    """
    class RequestStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending HR Approval'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'

    internship = models.ForeignKey(
        Internship,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='certificate_requests'
    )
    internship_period = models.OneToOneField(
        InternshipPeriod,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='certificate_request'
    )
    intern = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='certificate_requests'
    )
    requested_by_mentor = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='initiated_certificate_requests'
    )
    status = models.CharField(
        max_length=20,
        choices=RequestStatus.choices,
        default=RequestStatus.PENDING
    )
    rejection_reason = models.TextField(blank=True, default='')
    reviewed_by_hr = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='reviewed_certificate_requests'
    )
    certificate = models.OneToOneField(
        Certificate,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='linked_request'
    )
    requested_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'certificate_requests'
        ordering = ['-requested_at']

    def __str__(self):
        return f"CertificateRequest({self.intern.username} - {self.status})"


class EmailLog(models.Model):
    """
    Rule 8: Portal Notification and EmailLog come from the same domain event_id, de-duplicated.
    """
    class DeliveryStatus(models.TextChoices):
        SENT = 'SENT', 'Sent'
        FAILED = 'FAILED', 'Failed'
        LOGGED = 'LOGGED', 'Logged (Dev Console)'

    event_id = models.CharField(max_length=150, db_index=True)
    recipient_user = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='email_logs'
    )
    recipient_email = models.EmailField()
    subject = models.CharField(max_length=255)
    body = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=DeliveryStatus.choices,
        default=DeliveryStatus.SENT
    )
    error_message = models.TextField(blank=True, default='')
    retry_count = models.PositiveIntegerField(default=0)
    last_attempt_at = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'email_logs'
        ordering = ['-sent_at']
        constraints = [
            models.UniqueConstraint(
                fields=['event_id', 'recipient_email'],
                name='unique_event_recipient_email_log'
            )
        ]

    def __str__(self):
        return f"EmailLog({self.event_id} -> {self.recipient_email} [{self.status}])"


class ActivityLog(models.Model):
    """
    Rule 7: Every important action writes an ActivityLog (user, action, entity, timestamp).
    """
    actor = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='activity_logs'
    )
    actor_username = models.CharField(max_length=150, blank=True, default='system')
    actor_role = models.CharField(max_length=30, blank=True, default='SYSTEM')
    action = models.CharField(max_length=120, db_index=True)
    entity_type = models.CharField(max_length=100, db_index=True)
    entity_id = models.CharField(max_length=100, blank=True, default='')
    metadata = models.JSONField(default=dict, blank=True)
    ip_address = models.CharField(max_length=64, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'activity_logs'
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if self.actor and not self.actor_username:
            self.actor_username = self.actor.username
        if self.actor and (not self.actor_role or self.actor_role == 'SYSTEM'):
            self.actor_role = self.actor.role
        super().save(*args, **kwargs)

    def __str__(self):
        return f"ActivityLog({self.actor_username} [{self.actor_role}] {self.action} on {self.entity_type}#{self.entity_id})"


class SiteSetting(models.Model):
    """
    Canonical SiteSetting(logo) model storing swappable logo and site configuration.
    """
    key = models.CharField(max_length=80, unique=True, default='site_logo')
    site_name = models.CharField(max_length=120, default='Beat Internship Portal')
    logo = models.TextField(blank=True, default='/beat-logo.png')
    dark_logo = models.TextField(blank=True, default='/beat-logo.png')
    light_logo = models.TextField(blank=True, default='/beat-logo.png')
    mobile_logo = models.TextField(blank=True, default='/beat-logo.png')
    favicon = models.TextField(blank=True, default='/beat-logo.png')
    value = models.JSONField(default=dict, blank=True)
    updated_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='updated_site_settings'
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'site_settings'

    def __str__(self):
        return f"SiteSetting({self.key}: {self.site_name})"



