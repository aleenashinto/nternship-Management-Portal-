from rest_framework import serializers
from django.utils import timezone
import re
from .models import (
    User, UserRole, Project, ProjectAssignment,
    ExtensionRequest, PresentationSchedule, Certificate, Notification,
    WebsiteBranding, WebsiteTheme, InternDepartment, InternshipProgram,
    ImportHistory, InternStatusChoices,
    StaffAttendance, InternshipStructure, InternshipPeriod,
    SourceOption, Submission, Evaluation, MentorNote, EmailLog
)
from .intern_import_service import (
    generate_unique_intern_username,
    generate_temporary_password,
    is_special_beat_data_analytics,
    allocate_internship_periods_for_intern,
    can_regenerate_periods_for_intern,
)


class InternDepartmentSerializer(serializers.ModelSerializer):
    intern_count = serializers.SerializerMethodField()

    class Meta:
        model = InternDepartment
        fields = ['id', 'name', 'code', 'description', 'head_of_department', 'is_active', 'intern_count', 'created_at']
        read_only_fields = ['id', 'created_at']

    def get_intern_count(self, obj):
        return User.objects.filter(role=UserRole.INTERN).filter(
            models_q_dept(obj)
        ).count()


def models_q_dept(dept_obj):
    from django.db.models import Q
    return Q(department_ref=dept_obj) | Q(department__iexact=dept_obj.name)


class InternshipProgramSerializer(serializers.ModelSerializer):
    department_name = serializers.SerializerMethodField()

    class Meta:
        model = InternshipProgram
        fields = [
            'id', 'title', 'code', 'department', 'department_ref', 'department_name',
            'duration_weeks', 'description', 'skills_covered', 'is_active', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def get_department_name(self, obj):
        if obj.department_ref:
            return obj.department_ref.name
        return obj.department or 'Data Analytics'


class ImportHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ImportHistory
        fields = [
            'id', 'file_name', 'file_type', 'total_records', 'successful_records',
            'failed_records', 'skipped_records', 'updated_records', 'import_status',
            'error_details', 'imported_by', 'imported_by_name', 'imported_at'
        ]
        read_only_fields = ['id', 'imported_at']


class UserSerializer(serializers.ModelSerializer):
    assigned_intern_count = serializers.ReadOnlyField()
    assigned_mentor_name = serializers.SerializerMethodField()
    hr_contact_name = serializers.SerializerMethodField()
    full_name = serializers.CharField(required=False, allow_blank=True)
    fullName = serializers.CharField(source='full_name', required=False, allow_blank=True, write_only=True)
    courseName = serializers.CharField(source='course_name', required=False, allow_blank=True)
    courseCode = serializers.CharField(source='course_code', required=False, allow_blank=True)
    joiningDate = serializers.DateField(source='joining_date', required=False, allow_null=True)
    mustChangePassword = serializers.BooleanField(source='must_change_password', read_only=True)
    status = serializers.CharField(source='intern_status', required=False)
    department_id = serializers.PrimaryKeyRelatedField(
        source='department_ref', queryset=InternDepartment.objects.all(),
        required=False, allow_null=True
    )
    department_name = serializers.SerializerMethodField()
    mentor_id = serializers.PrimaryKeyRelatedField(
        source='assigned_mentor', queryset=User.objects.filter(role=UserRole.MENTOR),
        required=False, allow_null=True
    )
    hr_contact_id = serializers.PrimaryKeyRelatedField(
        source='hr_contact', queryset=User.objects.filter(role__in=[UserRole.HR, UserRole.ADMIN]),
        required=False, allow_null=True
    )
    created_at = serializers.DateTimeField(source='date_joined', read_only=True)
    createdAt = serializers.DateTimeField(source='date_joined', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = User
        fields = [
            'id', 'intern_code', 'username', 'password', 'email',
            'first_name', 'last_name', 'full_name', 'fullName',
            'role', 'phone', 'phone2', 'gender', 'college',
            'course', 'course_name', 'courseName', 'course_code', 'courseCode',
            'batch', 'joining_date', 'joiningDate',
            'department', 'department_id', 'department_name',
            'program', 'program_name', 'internship_role',
            'start_date', 'end_date', 'duration', 'internship_duration',
            'address', 'education_qualification',
            'source', 'work_start_time', 'work_end_time',
            'assigned_mentor', 'mentor_id', 'assigned_mentor_name', 'assigned_intern_count',
            'hr_contact', 'hr_contact_id', 'hr_contact_name',
            'status', 'intern_status', 'profile_photo',
            'must_change_password', 'mustChangePassword',
            'is_active', 'is_active_intern', 'created_by',
            'date_joined', 'created_at', 'createdAt', 'updated_at', 'updatedAt'
        ]
        read_only_fields = ['id', 'role', 'date_joined', 'created_at', 'createdAt', 'updated_at', 'updatedAt', 'mustChangePassword']

    def get_department_name(self, obj):
        if obj.department_ref:
            return obj.department_ref.name
        return obj.department or 'Data Analytics'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        name = f"{instance.first_name} {instance.last_name}".strip()
        full = name if name else instance.username
        data['full_name'] = full
        data['fullName'] = full
        data['status'] = instance.intern_status or 'Active'
        course_val = instance.course_name or instance.course or instance.education_qualification or ''
        data['course'] = course_val
        data['course_name'] = course_val
        data['courseName'] = course_val
        data['courseCode'] = instance.course_code or ''
        data['joiningDate'] = (instance.joining_date or instance.start_date).isoformat() if (instance.joining_date or instance.start_date) else None
        data['joining_date'] = data['joiningDate']
        data['mustChangePassword'] = bool(instance.must_change_password)
        if instance.department_ref and not data.get('department'):
            data['department'] = instance.department_ref.name
        if not data.get('intern_code') and instance.role == UserRole.INTERN:
            data['intern_code'] = f"INT-{timezone.now().year}-{instance.id:04d}"
        if instance.role == UserRole.INTERN:
            data['internship_periods'] = [
                {
                    'id': p.id,
                    'period_number': p.period_number,
                    'period_title': p.period_title,
                    'period_name': p.period_title,
                    'department': p.department,
                    'source': p.source,
                    'start_date': p.start_date.isoformat() if p.start_date else None,
                    'end_date': p.end_date.isoformat() if p.end_date else None,
                    'duration': p.duration,
                    'assigned_project': p.assigned_project_id,
                    'project': p.assigned_project_id,
                    'assigned_project_title': p.assigned_project.title if p.assigned_project else None,
                    'assigned_project_duration': p.assigned_project.project_duration if p.assigned_project else '1 Month',
                    'assigned_mentor': p.assigned_mentor_id,
                    'mentor': p.assigned_mentor_id,
                    'assigned_mentor_name': (
                        f"{p.assigned_mentor.first_name} {p.assigned_mentor.last_name}".strip() or p.assigned_mentor.username
                    ) if p.assigned_mentor else None,
                    'status': p.status,
                    'completion_date': p.completion_date.isoformat() if p.completion_date else None,
                    'progress_percentage': p.progress_percentage,
                    'evaluation_score': float(p.evaluation_score) if p.evaluation_score is not None else None,
                    'evaluation_feedback': p.evaluation_feedback,
                }
                for p in instance.internship_periods.select_related('assigned_project', 'assigned_mentor').all()
            ]
        return data

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        full_name = validated_data.pop('full_name', None)
        if full_name:
            parts = full_name.strip().split(' ', 1)
            validated_data['first_name'] = parts[0]
            validated_data['last_name'] = parts[1] if len(parts) > 1 else ''

        dept = validated_data.get('department', instance.department)
        src = validated_data.get('source', instance.source)
        if instance.role == UserRole.INTERN:
            dept_changed = (dept or '').strip().lower() != (instance.department or '').strip().lower()
            src_changed = (src or '').strip().lower() != (instance.source or '').strip().lower()
            if dept_changed or src_changed:
                allowed, reason = can_regenerate_periods_for_intern(instance)
                if not allowed:
                    raise serializers.ValidationError({'detail': reason})

        if instance.role == UserRole.INTERN and is_special_beat_data_analytics(dept, src):
            dur = (validated_data.get('duration') or validated_data.get('internship_duration') or '').strip()
            if dur and dur.lower() not in ('4 months', '4 month', '4', '16 weeks', '12 weeks'):
                raise serializers.ValidationError({
                    'duration': 'For Data Analytics + BEAT interns, total duration must be exactly 4 Months.'
                })
            validated_data['duration'] = '4 Months'
            validated_data['internship_duration'] = '4 Months'

        user = super().update(instance, validated_data)
        if password:
            user.set_password(password)
            user.save(update_fields=['password'])
        if user.role == UserRole.INTERN:
            try:
                allocate_internship_periods_for_intern(user)
            except ValueError as e:
                raise serializers.ValidationError({'detail': str(e)})
        return user

    def get_assigned_mentor_name(self, obj):
        if obj.assigned_mentor:
            name = f"{obj.assigned_mentor.first_name} {obj.assigned_mentor.last_name}".strip()
            return name if name else obj.assigned_mentor.username
        return None

    def get_hr_contact_name(self, obj):
        if obj.hr_contact:
            name = f"{obj.hr_contact.first_name} {obj.hr_contact.last_name}".strip()
            return name if name else obj.hr_contact.username
        return None


class MentorCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = [
            'id', 'username', 'password', 'first_name', 'last_name',
            'email', 'phone', 'work_start_time', 'work_end_time'
        ]

    def create(self, validated_data):
        password = validated_data.pop('password')
        mentor = User(
            role=UserRole.MENTOR,
            **validated_data
        )
        mentor.set_password(password)
        mentor.save()
        return mentor


class InternCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    username = serializers.CharField(required=False, allow_blank=True)
    full_name = serializers.CharField(required=False, allow_blank=True)
    fullName = serializers.CharField(write_only=True, required=False, allow_blank=True)
    courseName = serializers.CharField(write_only=True, required=False, allow_blank=True)
    courseCode = serializers.CharField(write_only=True, required=False, allow_blank=True)
    joiningDate = serializers.DateField(write_only=True, required=False, allow_null=True)
    status = serializers.CharField(source='intern_status', required=False, default='Active')
    department_id = serializers.PrimaryKeyRelatedField(
        source='department_ref', queryset=InternDepartment.objects.all(),
        required=False, allow_null=True
    )
    department_name = serializers.CharField(write_only=True, required=False, allow_blank=True)
    mentor_id = serializers.PrimaryKeyRelatedField(
        source='assigned_mentor', queryset=User.objects.filter(role=UserRole.MENTOR),
        required=False, allow_null=True
    )
    hr_contact_id = serializers.PrimaryKeyRelatedField(
        source='hr_contact', queryset=User.objects.filter(role__in=[UserRole.HR, UserRole.ADMIN]),
        required=False, allow_null=True
    )

    class Meta:
        model = User
        fields = [
            'id', 'intern_code', 'username', 'password',
            'first_name', 'last_name', 'full_name', 'fullName',
            'email', 'phone', 'phone2', 'gender', 'college',
            'course', 'course_name', 'courseName', 'course_code', 'courseCode',
            'batch', 'joining_date', 'joiningDate',
            'department', 'department_id', 'department_name',
            'program', 'program_name', 'internship_role',
            'start_date', 'end_date', 'duration', 'internship_duration',
            'address', 'education_qualification', 'source',
            'assigned_mentor', 'mentor_id', 'hr_contact', 'hr_contact_id',
            'status', 'intern_status', 'profile_photo', 'must_change_password'
        ]

    def validate(self, attrs):
        full_name = (attrs.pop('full_name', '') or attrs.pop('fullName', '')).strip()
        course_name_alias = attrs.pop('courseName', '').strip()
        course_code_alias = attrs.pop('courseCode', '').strip()
        joining_date_alias = attrs.pop('joiningDate', None)
        dept_name = attrs.pop('department_name', '').strip()

        if dept_name and not attrs.get('department'):
            attrs['department'] = dept_name
        if course_name_alias and not attrs.get('course_name'):
            attrs['course_name'] = course_name_alias
        if attrs.get('course_name') and not attrs.get('course'):
            attrs['course'] = attrs['course_name']
        elif attrs.get('course') and not attrs.get('course_name'):
            attrs['course_name'] = attrs['course']
        if course_code_alias and not attrs.get('course_code'):
            attrs['course_code'] = course_code_alias
        if joining_date_alias and not attrs.get('joining_date'):
            attrs['joining_date'] = joining_date_alias
        if attrs.get('joining_date') and not attrs.get('start_date'):
            attrs['start_date'] = attrs['joining_date']

        if full_name and not attrs.get('first_name'):
            parts = full_name.split(' ', 1)
            attrs['first_name'] = parts[0]
            attrs['last_name'] = parts[1] if len(parts) > 1 else ''
        elif not full_name:
            full_name = f"{attrs.get('first_name', '')} {attrs.get('last_name', '')}".strip()

        email = (attrs.get('email') or '').strip()
        if email and User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError({'email': 'An intern account with this email address already exists.'})

        username = (attrs.get('username') or '').strip()
        if not username:
            # Automatically generate firstname.lastname username
            attrs['username'] = generate_unique_intern_username(full_name or email.split('@')[0] or 'intern')
        else:
            if User.objects.filter(username__iexact=username).exists():
                attrs['username'] = generate_unique_intern_username(full_name or username)

        # Store full_name for password generation in create()
        attrs['_resolved_full_name'] = full_name or attrs['username']

        start_date = attrs.get('start_date')
        end_date = attrs.get('end_date')
        if start_date and end_date and start_date > end_date:
            raise serializers.ValidationError({'end_date': 'Internship start date must not be after end date.'})

        dept_val = attrs.get('department') or 'Data Analytics'
        src_val = attrs.get('source') or 'Direct'
        if is_special_beat_data_analytics(dept_val, src_val):
            dur_val = (attrs.get('duration') or attrs.get('internship_duration') or '').strip()
            if dur_val and dur_val.lower() not in ('4 months', '4 month', '4', '16 weeks', '12 weeks'):
                raise serializers.ValidationError({
                    'duration': 'For Data Analytics + BEAT interns, total duration must be exactly 4 Months.'
                })
            attrs['duration'] = '4 Months'
            attrs['internship_duration'] = '4 Months'

        return attrs

    def create(self, validated_data):
        resolved_full_name = validated_data.pop('_resolved_full_name', '')
        password = validated_data.pop('password', None)
        course_code = validated_data.get('course_code') or ''
        auto_generated = False

        if not password:
            auto_generated = True
            if course_code:
                password = generate_temporary_password(resolved_full_name, course_code)
            else:
                password = generate_temporary_password(resolved_full_name, 'INT01')

        if 'must_change_password' not in validated_data:
            validated_data['must_change_password'] = True

        status_val = validated_data.get('intern_status', 'Active')
        is_active_flag = status_val not in ['Inactive', 'Terminated', 'Completed']

        intern = User(
            role=UserRole.INTERN,
            is_active_intern=is_active_flag,
            **validated_data
        )
        intern.set_password(password)
        intern.save()
        allocate_internship_periods_for_intern(intern)
        intern._generated_temporary_password = password if auto_generated else password
        return intern


class ProjectSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    active_assignments_count = serializers.SerializerMethodField()
    description = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = Project
        fields = [
            'id', 'title', 'department', 'duration_value', 'duration_unit',
            'project_duration', 'duration_months',
            'tools_used', 'instructions', 'description', 'instruction_pdf',
            'data_source_type', 'data_source_description', 'data_source_file',
            'created_by', 'created_by_name', 'active_assignments_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']
        extra_kwargs = {
            'instructions': {'required': False, 'allow_blank': True},
            'tools_used': {'required': False},
            'project_duration': {'required': False, 'allow_blank': True},
        }

    def validate_instruction_pdf(self, value):
        if value:
            ext = value.name.rsplit('.', 1)[-1].lower() if '.' in value.name else ''
            if ext != 'pdf':
                raise serializers.ValidationError('Instruction Document must be a PDF file (.pdf only).')
            if getattr(value, 'size', 0) > 25 * 1024 * 1024:
                raise serializers.ValidationError('Instruction PDF exceeds the 25 MB size limit.')
            head = value.read(5)
            value.seek(0)
            if not head.startswith(b'%PDF'):
                raise serializers.ValidationError('Uploaded file does not have a valid PDF signature (%PDF).')
        return value

    def validate_data_source_file(self, value):
        if value:
            blocked_exts = {'exe', 'bat', 'cmd', 'sh', 'ps1', 'js', 'mjs', 'html', 'htm', 'php', 'dll', 'vbs'}
            ext = value.name.rsplit('.', 1)[-1].lower() if '.' in value.name else ''
            if ext in blocked_exts:
                raise serializers.ValidationError(f'File type .{ext} is not permitted for security reasons.')
            if getattr(value, 'size', 0) > 25 * 1024 * 1024:
                raise serializers.ValidationError('Dataset file exceeds the 25 MB size limit.')
        return value

    def validate(self, attrs):
        desc = attrs.pop('description', '')
        if desc and not attrs.get('instructions'):
            attrs['instructions'] = desc
        if not attrs.get('instructions') and not self.instance:
            attrs['instructions'] = 'Complete project milestones and submit analytics deliverable.'
        if not attrs.get('tools_used') and not self.instance:
            attrs['tools_used'] = ['Python', 'SQL', 'Power BI']

        dur_val = attrs.get('duration_value')
        dur_unit = attrs.get('duration_unit')
        if dur_val and dur_unit:
            unit_label = {
                'MONTHS': 'Month' if dur_val == 1 else 'Months',
                'WEEKS': 'Week' if dur_val == 1 else 'Weeks',
                'DAYS': 'Day' if dur_val == 1 else 'Days',
            }.get(str(dur_unit).upper(), 'Months')
            attrs['project_duration'] = f"{dur_val} {unit_label}"
            if str(dur_unit).upper() == 'MONTHS':
                attrs['duration_months'] = dur_val
        elif attrs.get('project_duration'):
            m = re.match(r'^(\d+)\s*(month|months|week|weeks|day|days)', str(attrs['project_duration']).strip(), re.I)
            if m:
                num = int(m.group(1))
                u_str = m.group(2).lower()
                attrs['duration_value'] = num
                if 'week' in u_str:
                    attrs['duration_unit'] = 'WEEKS'
                elif 'day' in u_str:
                    attrs['duration_unit'] = 'DAYS'
                else:
                    attrs['duration_unit'] = 'MONTHS'
                    attrs['duration_months'] = num

        return attrs

    def validate_project_duration(self, value):
        v = (value or '').strip()
        return v or '1 Month'

    def get_created_by_name(self, obj):
        return obj.created_by.get_full_name() or obj.created_by.username

    def get_active_assignments_count(self, obj):
        if hasattr(obj, '_prefetched_objects_cache') and 'assignments' in obj._prefetched_objects_cache:
            return len(obj._prefetched_objects_cache['assignments'])
        return obj.assignments.count()


class SubmissionSerializer(serializers.ModelSerializer):
    submitted_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Submission
        fields = [
            'id', 'assignment', 'version', 'submitted_by', 'submitted_by_name',
            'submission_file', 'submission_link', 'submission_notes', 'submitted_at'
        ]
        read_only_fields = ['id', 'version', 'submitted_by', 'submitted_at']

    def get_submitted_by_name(self, obj):
        return obj.submitted_by.get_full_name() or obj.submitted_by.username


class EvaluationSerializer(serializers.ModelSerializer):
    evaluated_by_name = serializers.SerializerMethodField()
    submission_version = serializers.IntegerField(source='submission.version', read_only=True, default=None)

    class Meta:
        model = Evaluation
        fields = [
            'id', 'assignment', 'submission', 'submission_version',
            'evaluated_by', 'evaluated_by_name', 'score', 'feedback',
            'decision', 'evaluated_at'
        ]
        read_only_fields = ['id', 'evaluated_by', 'evaluated_at']

    def get_evaluated_by_name(self, obj):
        return obj.evaluated_by.get_full_name() or obj.evaluated_by.username


class MentorNoteSerializer(serializers.ModelSerializer):
    mentor_name = serializers.SerializerMethodField()
    intern_name = serializers.SerializerMethodField()

    class Meta:
        model = MentorNote
        fields = [
            'id', 'intern', 'intern_name', 'mentor', 'mentor_name',
            'internship', 'assignment', 'note_date', 'content', 'created_at'
        ]
        read_only_fields = ['id', 'mentor', 'created_at']

    def get_mentor_name(self, obj):
        return obj.mentor.get_full_name() or obj.mentor.username

    def get_intern_name(self, obj):
        return obj.intern.get_full_name() or obj.intern.username


class ProjectAssignmentSerializer(serializers.ModelSerializer):
    project_title = serializers.CharField(source='project.title', read_only=True)
    project_details = ProjectSerializer(source='project', read_only=True)
    intern_name = serializers.SerializerMethodField()
    intern_email = serializers.EmailField(source='intern.email', read_only=True)
    mentor_name = serializers.SerializerMethodField()
    internship_period_title = serializers.CharField(source='internship_period.period_title', read_only=True, default=None)
    submissions = SubmissionSerializer(many=True, read_only=True)
    evaluations = EvaluationSerializer(many=True, read_only=True)
    submission_versions_count = serializers.SerializerMethodField()

    class Meta:
        model = ProjectAssignment
        fields = [
            'id', 'project', 'project_title', 'project_details',
            'intern', 'intern_name', 'intern_email',
            'mentor', 'mentor_name',
            'internship_period', 'internship_period_title',
            'assigned_date', 'due_date', 'status',
            'submission_file', 'submission_notes', 'submitted_at',
            'score', 'evaluation_notes', 'evaluated_at',
            'submissions', 'evaluations', 'submission_versions_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'mentor', 'submitted_at', 'evaluated_at',
            'created_at', 'updated_at'
        ]

    def get_submission_versions_count(self, obj):
        if hasattr(obj, '_prefetched_objects_cache') and 'submissions' in obj._prefetched_objects_cache:
            return len(obj._prefetched_objects_cache['submissions'])
        return obj.submissions.count()

    def get_intern_name(self, obj):
        return obj.intern.get_full_name() or obj.intern.username

    def get_mentor_name(self, obj):
        return obj.mentor.get_full_name() or obj.mentor.username


class ExtensionRequestSerializer(serializers.ModelSerializer):
    intern_name = serializers.SerializerMethodField()
    project_title = serializers.CharField(source='assignment.project.title', read_only=True)
    current_due_date = serializers.DateField(source='assignment.due_date', read_only=True)

    class Meta:
        model = ExtensionRequest
        fields = [
            'id', 'assignment', 'project_title', 'current_due_date',
            'intern', 'intern_name', 'reason', 'requested_date',
            'status', 'mentor_notes', 'created_at', 'reviewed_at'
        ]
        read_only_fields = ['id', 'intern', 'status', 'mentor_notes', 'created_at', 'reviewed_at']

    def get_intern_name(self, obj):
        return obj.intern.get_full_name() or obj.intern.username


class PresentationScheduleSerializer(serializers.ModelSerializer):
    project_title = serializers.CharField(source='project.title', read_only=True)
    intern_name = serializers.SerializerMethodField()
    mentor_name = serializers.SerializerMethodField()

    class Meta:
        model = PresentationSchedule
        fields = [
            'id', 'project', 'project_title', 'assignment',
            'intern', 'intern_name', 'mentor', 'mentor_name',
            'presentation_date', 'presentation_time', 'google_meet_link',
            'status', 'notes', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'mentor', 'created_at', 'updated_at']

    def get_intern_name(self, obj):
        return obj.intern.get_full_name() or obj.intern.username

    def get_mentor_name(self, obj):
        return obj.mentor.get_full_name() or obj.mentor.username


class CertificateSerializer(serializers.ModelSerializer):
    intern_name = serializers.SerializerMethodField()
    intern_email = serializers.EmailField(source='intern.email', read_only=True)
    approved_by_name = serializers.SerializerMethodField()
    completed_by_mentor_name = serializers.SerializerMethodField()
    completed_projects_count = serializers.SerializerMethodField()
    period_title = serializers.CharField(source='internship_period.period_title', read_only=True, default=None)
    period_number = serializers.IntegerField(source='internship_period.period_number', read_only=True, default=None)
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = Certificate
        fields = [
            'id', 'intern', 'intern_name', 'intern_email',
            'internship_period', 'period_title', 'period_number',
            'completed_by_mentor', 'completed_by_mentor_name',
            'start_date', 'end_date', 'completion_date',
            'status', 'certificate_number', 'certificate_file', 'download_url',
            'rejection_reason', 'approved_by', 'approved_by_name',
            'completed_projects_count', 'request_date', 'approval_date'
        ]
        read_only_fields = [
            'id', 'intern', 'certificate_number', 'certificate_file',
            'approved_by', 'request_date', 'approval_date'
        ]

    def get_intern_name(self, obj):
        return obj.intern.get_full_name() or obj.intern.username

    def get_approved_by_name(self, obj):
        if obj.approved_by:
            return obj.approved_by.get_full_name() or obj.approved_by.username
        return None

    def get_completed_by_mentor_name(self, obj):
        mentor = obj.completed_by_mentor or obj.intern.assigned_mentor
        if mentor:
            return mentor.get_full_name() or mentor.username
        return None

    def get_completed_projects_count(self, obj):
        return obj.intern.project_assignments.filter(status='COMPLETED').count()

    def get_download_url(self, obj):
        if obj.status == 'APPROVED' and obj.certificate_file:
            return f"/api/certificates/{obj.id}/download/"
        return None


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['id', 'event_id', 'title', 'message', 'notification_type', 'is_read', 'link', 'created_at']
        read_only_fields = ['id', 'event_id', 'created_at']


class EmailLogSerializer(serializers.ModelSerializer):
    recipient_name = serializers.SerializerMethodField()

    class Meta:
        model = EmailLog
        fields = [
            'id', 'event_id', 'recipient_user', 'recipient_name', 'recipient_email',
            'subject', 'body', 'status', 'error_message',
            'retry_count', 'last_attempt_at', 'sent_at'
        ]
        read_only_fields = ['id', 'sent_at', 'last_attempt_at', 'retry_count']

    def get_recipient_name(self, obj):
        if obj.recipient_user:
            return obj.recipient_user.get_full_name() or obj.recipient_user.username
        return obj.recipient_email


class WebsiteBrandingSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebsiteBranding
        fields = [
            'id', 'site_name', 'primary_logo', 'dark_logo',
            'light_logo', 'mobile_logo', 'favicon', 'updated_at'
        ]
        read_only_fields = ['id', 'updated_at']


class WebsiteThemeSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebsiteTheme
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class StaffAttendanceSerializer(serializers.ModelSerializer):
    total_hours = serializers.DecimalField(
        source='total_working_hours', max_digits=6, decimal_places=2, read_only=True
    )
    corrected_by_name = serializers.SerializerMethodField()
    is_overnight = serializers.SerializerMethodField()

    class Meta:
        model = StaffAttendance
        fields = [
            'id', 'user', 'employee_name', 'employee_code', 'role',
            'date', 'punch_in_time', 'punch_out_time',
            'total_working_hours', 'total_hours', 'working_hours_display',
            'status', 'notes',
            'is_flagged_missing_punch_out', 'auto_closed',
            'is_manually_corrected', 'correction_reason',
            'corrected_by', 'corrected_by_name', 'corrected_at',
            'is_overnight', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'user', 'employee_name', 'employee_code', 'role',
            'total_working_hours', 'total_hours', 'working_hours_display',
            'is_flagged_missing_punch_out', 'auto_closed',
            'is_manually_corrected', 'correction_reason',
            'corrected_by', 'corrected_by_name', 'corrected_at',
            'created_at', 'updated_at'
        ]

    def get_corrected_by_name(self, obj):
        if obj.corrected_by:
            return obj.corrected_by.get_full_name() or obj.corrected_by.username
        return None

    def get_is_overnight(self, obj):
        if obj.punch_in_time and obj.punch_out_time:
            in_local = timezone.localtime(obj.punch_in_time) if timezone.is_aware(obj.punch_in_time) else obj.punch_in_time
            out_local = timezone.localtime(obj.punch_out_time) if timezone.is_aware(obj.punch_out_time) else obj.punch_out_time
            return out_local.date() > in_local.date()
        return False


class InternshipStructureSerializer(serializers.ModelSerializer):
    active_internships_count = serializers.SerializerMethodField()
    active_interns_count = serializers.SerializerMethodField()
    planned_projects_count = serializers.IntegerField(source='number_of_projects', read_only=True)
    actual_projects_count = serializers.SerializerMethodField()
    display_duration = serializers.SerializerMethodField()
    duration_months = serializers.IntegerField(source='total_duration_months', required=False)
    total_projects = serializers.IntegerField(source='number_of_projects', required=False)

    class Meta:
        model = InternshipStructure
        fields = [
            'id', 'department', 'source', 'total_duration_months', 'duration_months',
            'total_duration', 'display_duration',
            'number_of_projects', 'total_projects', 'planned_projects_count', 'actual_projects_count',
            'description', 'is_active',
            'active_internships_count', 'active_interns_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_active_internships_count(self, obj):
        return InternshipPeriod.objects.filter(structure=obj).values('intern_id').distinct().count()

    def get_active_interns_count(self, obj):
        qs = User.objects.filter(role=UserRole.INTERN, department__iexact=obj.department)
        if obj.source and obj.source.upper() != 'ALL':
            qs = qs.filter(source__iexact=obj.source)
        return qs.count()

    def get_actual_projects_count(self, obj):
        # Count reusable projects created for this department OR distinct projects assigned to matching interns
        dept_projects = Project.objects.filter(department__iexact=obj.department).count()
        intern_qs = User.objects.filter(role=UserRole.INTERN, department__iexact=obj.department)
        if obj.source and obj.source.upper() != 'ALL':
            intern_qs = intern_qs.filter(source__iexact=obj.source)
        assigned_distinct = ProjectAssignment.objects.filter(
            intern__in=intern_qs
        ).values('project_id').distinct().count()
        return max(dept_projects, assigned_distinct)

    def get_display_duration(self, obj):
        if is_special_beat_data_analytics(obj.department, obj.source):
            return '4 Months (4 × 1-Month)'
        unit = 'Month' if obj.total_duration_months == 1 else 'Months'
        return f"{obj.total_duration_months} {unit}"

    def validate(self, attrs):
        dept = (attrs.get('department') or getattr(self.instance, 'department', '')).strip()
        src = (attrs.get('source') or getattr(self.instance, 'source', 'ALL') or 'ALL').strip()
        months = attrs.get('total_duration_months', getattr(self.instance, 'total_duration_months', 1))
        num_proj = attrs.get('number_of_projects', getattr(self.instance, 'number_of_projects', 1))

        if months < 1:
            raise serializers.ValidationError({'total_duration_months': 'Total duration must be at least 1 month.'})
        if num_proj < 1:
            raise serializers.ValidationError({'number_of_projects': 'Number of projects must be at least 1.'})

        if is_special_beat_data_analytics(dept, src):
            if months != 4 or num_proj != 4:
                raise serializers.ValidationError(
                    'For Data Analytics + BEAT, total duration must be 4 Months and number of projects must be 4.'
                )

        qs = InternshipStructure.objects.filter(department__iexact=dept, source__iexact=src)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                f"An internship structure for department '{dept}' and source '{src}' already exists."
            )
        attrs['source'] = src
        return attrs


class InternshipPeriodSerializer(serializers.ModelSerializer):
    intern_name = serializers.SerializerMethodField()
    intern_code = serializers.SerializerMethodField()
    intern_email = serializers.EmailField(source='intern.email', read_only=True)
    period_name = serializers.CharField(source='period_title', required=False)
    project = serializers.PrimaryKeyRelatedField(
        source='assigned_project', queryset=Project.objects.all(), required=False, allow_null=True
    )
    mentor = serializers.PrimaryKeyRelatedField(
        source='assigned_mentor', queryset=User.objects.filter(role=UserRole.MENTOR), required=False, allow_null=True
    )
    assigned_project_title = serializers.CharField(source='assigned_project.title', read_only=True, default=None)
    assigned_project_duration = serializers.CharField(source='assigned_project.project_duration', read_only=True, default='1 Month')
    assigned_mentor_name = serializers.SerializerMethodField()
    override_by_name = serializers.SerializerMethodField()
    admin_override = serializers.SerializerMethodField()

    class Meta:
        model = InternshipPeriod
        fields = [
            'id', 'intern', 'intern_name', 'intern_code', 'intern_email',
            'structure', 'department', 'source',
            'period_number', 'period_title', 'period_name', 'start_date', 'end_date', 'duration',
            'assigned_project', 'project', 'assigned_project_title', 'assigned_project_duration',
            'assigned_mentor', 'mentor', 'assigned_mentor_name',
            'status', 'completion_date', 'progress_percentage',
            'evaluation_score', 'evaluation_feedback',
            'override_by', 'override_by_name', 'override_reason', 'admin_override',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_admin_override(self, obj):
        return bool(obj.override_by_id or obj.override_reason)

    def get_intern_name(self, obj):
        return f"{obj.intern.first_name} {obj.intern.last_name}".strip() or obj.intern.username

    def get_intern_code(self, obj):
        return obj.intern.intern_code or f"INT-{timezone.now().year}-{obj.intern_id:04d}"

    def get_assigned_mentor_name(self, obj):
        if obj.assigned_mentor:
            return f"{obj.assigned_mentor.first_name} {obj.assigned_mentor.last_name}".strip() or obj.assigned_mentor.username
        return None

    def get_override_by_name(self, obj):
        if obj.override_by:
            return f"{obj.override_by.first_name} {obj.override_by.last_name}".strip() or obj.override_by.username
        return None


class SourceOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = SourceOption
        fields = ['id', 'name', 'code', 'description', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


