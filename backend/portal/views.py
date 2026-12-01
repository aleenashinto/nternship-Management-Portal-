from rest_framework import viewsets, permissions, status, serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.db.models import Count, Q, Avg
from django.shortcuts import get_object_or_404
from datetime import timedelta

from django.http import HttpResponse
from .models import (
    User, UserRole, Project, ProjectAssignment, ProjectAssignmentStatus,
    ExtensionRequest, PresentationSchedule, Certificate, Notification,
    WebsiteBranding, WebsiteTheme, InternDepartment, InternshipProgram,
    ImportHistory, InternStatusChoices,
    StaffAttendance, InternshipStructure, InternshipPeriod,
    SourceOption, InternProfile, Internship, MentorAssignment,
    Submission, Evaluation, MentorNote, CertificateTemplate,
    CertificateRequest, EmailLog, ActivityLog, SiteSetting
)
from .serializers import (
    UserSerializer, MentorCreateSerializer, InternCreateSerializer,
    ProjectSerializer, ProjectAssignmentSerializer, ExtensionRequestSerializer,
    PresentationScheduleSerializer, CertificateSerializer, NotificationSerializer,
    WebsiteBrandingSerializer, WebsiteThemeSerializer,
    InternDepartmentSerializer, InternshipProgramSerializer, ImportHistorySerializer,
    StaffAttendanceSerializer, InternshipStructureSerializer, InternshipPeriodSerializer,
    SourceOptionSerializer, SubmissionSerializer, EvaluationSerializer, MentorNoteSerializer,
    EmailLogSerializer
)
from rest_framework_simplejwt.tokens import RefreshToken
from django.core.cache import cache
from .services import send_notification_and_email, generate_certificate_pdf, retry_email_log
from .events import DomainEventType, dispatch_domain_event
from .intern_import_service import (
    SYSTEM_FIELDS, ensure_default_departments_and_programs,
    auto_detect_column_mapping, parse_uploaded_table_file,
    validate_import_rows, execute_import_confirm, sanitize_spreadsheet_cell,
    generate_unique_intern_username, generate_temporary_password,
    allocate_internship_periods_for_intern, is_special_beat_data_analytics
)


# --- Custom Permissions ---

class IsHR(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in [UserRole.HR, UserRole.ADMIN]

class IsMentor(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in [UserRole.MENTOR, UserRole.ADMIN]

class IsHROrMentor(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in [UserRole.HR, UserRole.MENTOR, UserRole.ADMIN]

class IsIntern(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in [UserRole.INTERN, UserRole.ADMIN]

class IsAdminUserRole(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == UserRole.ADMIN


def record_activity_log(actor, action, entity_type, entity_id='', metadata=None, request=None):
    """Rule 7: Every important action writes an ActivityLog (user, action, entity, timestamp)."""
    ip_addr = ''
    if request is not None:
        ip_addr = request.META.get('REMOTE_ADDR') or ''
    if isinstance(metadata, str):
        meta_obj = {'detail': metadata}
    elif isinstance(metadata, dict):
        meta_obj = metadata
    else:
        meta_obj = {}
    return ActivityLog.objects.create(
        actor=actor if (actor and getattr(actor, 'is_authenticated', False)) else None,
        actor_username=getattr(actor, 'username', 'system') if actor else 'system',
        actor_role=getattr(actor, 'role', 'SYSTEM') if actor else 'SYSTEM',
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id or ''),
        metadata=meta_obj,
        ip_address=ip_addr,
    )


# --- Authentication, Login Rate-Limiting & First-Login Password Change ---

class PortalLoginView(APIView):
    permission_classes = [permissions.AllowAny]

    MAX_ATTEMPTS = 5
    LOCKOUT_SECONDS = 300  # 5 minutes

    def post(self, request):
        username_raw = (request.data.get('username') or request.data.get('email') or '').strip()
        password_raw = request.data.get('password') or ''

        if not username_raw or not password_raw:
            return Response(
                {'detail': 'Username and password are required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        ip_addr = request.META.get('REMOTE_ADDR') or 'local'
        cache_key = f"login_attempts:{ip_addr}:{username_raw.lower()}"
        attempts = cache.get(cache_key, 0)
        if attempts >= self.MAX_ATTEMPTS:
            return Response(
                {'detail': 'Too many failed login attempts. Please wait 5 minutes before trying again.'},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )

        alias_map = {
            'hr manager': 'hr_manager',
            'hrmanager': 'hr_manager',
            'hr': 'hr_manager',
            'lead mentor': 'lead_mentor',
            'leadmentor': 'lead_mentor',
            'mentor': 'lead_mentor',
            'administrator': 'admin',
        }
        lookup_username = alias_map.get(username_raw.lower(), username_raw)

        user = (
            User.objects.filter(username__iexact=lookup_username).first()
            or User.objects.filter(email__iexact=lookup_username).first()
            or User.objects.filter(username__iexact=username_raw.replace(' ', '_')).first()
        )

        if not user or not user.check_password(password_raw):
            cache.set(cache_key, attempts + 1, self.LOCKOUT_SECONDS)
            return Response(
                {'detail': 'Invalid username or password. Please try again.'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # Check account status (C-09)
        if not user.is_active or (
            user.role == UserRole.INTERN and user.intern_status in ['Inactive', 'Terminated']
        ):
            return Response(
                {'detail': 'Your account is currently deactivated. Please contact your Administrator or HR.'},
                status=status.HTTP_403_FORBIDDEN
            )

        cache.delete(cache_key)
        refresh = RefreshToken.for_user(user)
        user_data = UserSerializer(user).data
        record_activity_log(
            user, 'USER_LOGIN', 'User', user.id,
            {'username': user.username, 'role': user.role},
            request=request
        )

        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': user_data,
            'must_change_password': bool(user.must_change_password),
            'mustChangePassword': bool(user.must_change_password),
        })


class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        current_password = request.data.get('current_password') or request.data.get('currentPassword') or ''
        new_password = request.data.get('new_password') or request.data.get('newPassword') or ''
        confirm_password = request.data.get('confirm_password') or request.data.get('confirmPassword') or new_password

        if current_password and not user.check_password(current_password):
            return Response(
                {'detail': 'Current password is incorrect.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not new_password or len(new_password) < 8:
            return Response(
                {'detail': 'New password must be at least 8 characters long.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if new_password.isdigit() or not any(ch.isalpha() for ch in new_password) or not any(ch.isdigit() for ch in new_password):
            return Response(
                {'detail': 'Weak password: new password must contain both letters and numbers (min. 8 characters).'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if new_password != confirm_password:
            return Response(
                {'detail': 'New password and confirmation password do not match.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if user.check_password(new_password):
            return Response(
                {'detail': 'New password must be different from your temporary initial password.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        full_name = f"{user.first_name} {user.last_name}".strip() or user.username
        temp_pattern = generate_temporary_password(full_name, user.course_code or 'INT01')
        if new_password.lower() == temp_pattern.lower():
            return Response(
                {'detail': 'For security, your permanent password cannot be your name combined with your course code.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user.set_password(new_password)
        user.must_change_password = False
        user.save(update_fields=['password', 'must_change_password'])
        record_activity_log(
            user, 'PASSWORD_CHANGED', 'User', user.id,
            {'username': user.username, 'first_login_completed': True},
            request=request
        )

        return Response({
            'status': 'password_changed',
            'must_change_password': False,
            'mustChangePassword': False,
            'user': UserSerializer(user).data,
        })


# --- Current User Profile ---

class CurrentUserProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# --- Phase 8: Shared Dashboard Analytics Helpers ---

def _build_org_dashboard_breakdowns():
    """
    Computes mentor-wise distribution, department breakdown, source breakdown,
    today's attendance summary, assignment status breakdown, and completion stats
    for Admin and HR dashboards.
    """
    now = timezone.now()
    today = timezone.localdate(now) if timezone.is_aware(now) else now.date()

    # 1. Mentor-wise distribution
    mentors = User.objects.filter(role=UserRole.MENTOR).order_by('first_name', 'username')
    mentor_distribution = []
    for m in mentors:
        m_interns = User.objects.filter(role=UserRole.INTERN, assigned_mentor=m)
        m_assigns = ProjectAssignment.objects.filter(intern__assigned_mentor=m)
        mentor_distribution.append({
            'mentor_id': m.id,
            'mentor_name': m.get_full_name() or m.username,
            'email': m.email,
            'intern_count': m_interns.count(),
            'active_intern_count': m_interns.filter(is_active_intern=True).count(),
            'completed_projects': m_assigns.filter(status=ProjectAssignmentStatus.COMPLETED).count(),
            'pending_projects': m_assigns.exclude(status=ProjectAssignmentStatus.COMPLETED).count(),
        })

    # 2. Department breakdown
    interns_qs = User.objects.filter(role=UserRole.INTERN)
    dept_map = {}
    source_map = {}
    for intr in interns_qs:
        d_name = (intr.department or 'Other').strip() or 'Other'
        if d_name not in dept_map:
            dept_map[d_name] = {'department': d_name, 'intern_count': 0, 'active_count': 0}
        dept_map[d_name]['intern_count'] += 1
        if intr.is_active_intern:
            dept_map[d_name]['active_count'] += 1

        s_name = (intr.source or 'Direct DatGUC').strip() or 'Direct DatGUC'
        if s_name not in source_map:
            source_map[s_name] = {'source': s_name, 'intern_count': 0, 'active_count': 0}
        source_map[s_name]['intern_count'] += 1
        if intr.is_active_intern:
            source_map[s_name]['active_count'] += 1

    department_breakdown = sorted(dept_map.values(), key=lambda x: (-x['intern_count'], x['department']))
    source_breakdown = sorted(source_map.values(), key=lambda x: (-x['intern_count'], x['source']))

    # 3. Assignment status breakdown
    total_assignments = ProjectAssignment.objects.count()
    completed_assignments = ProjectAssignment.objects.filter(status=ProjectAssignmentStatus.COMPLETED).count()
    status_breakdown = [
        {'name': 'Completed', 'value': completed_assignments},
        {
            'name': 'Submitted / Review',
            'value': ProjectAssignment.objects.filter(
                status__in=[
                    ProjectAssignmentStatus.SUBMITTED,
                    ProjectAssignmentStatus.UNDER_REVIEW,
                    ProjectAssignmentStatus.RESUBMITTED,
                ]
            ).count(),
        },
        {
            'name': 'In Progress / Assigned',
            'value': ProjectAssignment.objects.filter(
                status__in=[ProjectAssignmentStatus.ASSIGNED, ProjectAssignmentStatus.IN_PROGRESS]
            ).count(),
        },
        {
            'name': 'Revision Required',
            'value': ProjectAssignment.objects.filter(status=ProjectAssignmentStatus.REVISION_REQUIRED).count(),
        },
        {
            'name': 'Overdue',
            'value': ProjectAssignment.objects.filter(status=ProjectAssignmentStatus.OVERDUE).count(),
        },
    ]

    # 4. Today's attendance summary
    today_att = StaffAttendance.objects.filter(date=today)
    present_user_ids = set(today_att.values_list('user_id', flat=True))
    from django.conf import settings as django_settings
    enabled_roles = getattr(django_settings, 'ATTENDANCE_ENABLED_ROLES', ['HR', 'MENTOR', 'INTERN', 'ADMIN'])
    total_eligible = User.objects.filter(is_active=True, role__in=enabled_roles).exclude(
        intern_status__in=['Inactive', 'Terminated']
    ).count()
    attendance_today = {
        'date': today.isoformat(),
        'present_today': len(present_user_ids),
        'active_sessions': StaffAttendance.objects.filter(punch_out_time__isnull=True).count(),
        'completed_today': today_att.filter(punch_out_time__isnull=False).values('user_id').distinct().count(),
        'not_punched_in_count': max(0, total_eligible - len(present_user_ids)),
        'flagged_missing_punch_out': StaffAttendance.objects.filter(is_flagged_missing_punch_out=True).count(),
    }

    # 5. Completion statistics
    certs_pending = Certificate.objects.filter(status='PENDING').count()
    certs_approved = Certificate.objects.filter(status='APPROVED').count()
    certs_rejected = Certificate.objects.filter(status='REJECTED').count()
    completion_stats = {
        'assignments_total': total_assignments,
        'assignments_completed': completed_assignments,
        'assignments_completion_rate': round((completed_assignments / total_assignments) * 100, 1) if total_assignments else 0.0,
        'certificates_pending': certs_pending,
        'certificates_approved': certs_approved,
        'certificates_rejected': certs_rejected,
    }

    return {
        'mentor_distribution': mentor_distribution,
        'department_breakdown': department_breakdown,
        'source_breakdown': source_breakdown,
        'status_breakdown': status_breakdown,
        'attendance_today': attendance_today,
        'completion_stats': completion_stats,
    }


# --- HR Module ---

class HRDashboardView(APIView):
    permission_classes = [IsHR]

    def get(self, request):
        today = timezone.localdate(timezone.now())

        # Auto-update overdue assignments
        ProjectAssignment.objects.filter(
            due_date__lt=today
        ).exclude(
            status__in=[
                ProjectAssignmentStatus.COMPLETED,
                ProjectAssignmentStatus.SUBMITTED,
                ProjectAssignmentStatus.UNDER_REVIEW,
                ProjectAssignmentStatus.RESUBMITTED,
            ]
        ).update(status=ProjectAssignmentStatus.OVERDUE)

        total_mentors = User.objects.filter(role=UserRole.MENTOR).count()
        total_interns = User.objects.filter(role=UserRole.INTERN).count()
        active_interns = User.objects.filter(role=UserRole.INTERN, is_active_intern=True).count()
        interns_without_mentor = User.objects.filter(role=UserRole.INTERN, assigned_mentor__isnull=True).count()

        total_assignments = ProjectAssignment.objects.count()
        completed_projects = ProjectAssignment.objects.filter(status=ProjectAssignmentStatus.COMPLETED).count()
        pending_projects = ProjectAssignment.objects.filter(
            status__in=[
                ProjectAssignmentStatus.ASSIGNED,
                ProjectAssignmentStatus.IN_PROGRESS,
                ProjectAssignmentStatus.SUBMITTED,
                ProjectAssignmentStatus.UNDER_REVIEW,
                ProjectAssignmentStatus.REVISION_REQUIRED,
                ProjectAssignmentStatus.RESUBMITTED,
            ]
        ).count()
        overdue_projects = ProjectAssignment.objects.filter(status=ProjectAssignmentStatus.OVERDUE).count()

        pending_certificates = Certificate.objects.filter(status='PENDING').count()
        approved_certificates = Certificate.objects.filter(status='APPROVED').count()
        completed_internships = InternshipPeriod.objects.filter(
            status__in=['Completed', 'Certificate Pending', 'Certificate Approved']
        ).count()
        if completed_internships == 0:
            completed_internships = Certificate.objects.filter(status__in=['PENDING', 'APPROVED']).count()
        active_internships = InternshipPeriod.objects.filter(
            status__in=['Not Started', 'Ongoing']
        ).count()
        if active_internships == 0:
            active_internships = active_interns
        recent_pending_certs = Certificate.objects.filter(status='PENDING').select_related(
            'intern', 'internship_period', 'completed_by_mentor'
        ).order_by('-request_date')[:10]
        cert_serializer = CertificateSerializer(recent_pending_certs, many=True)

        breakdowns = _build_org_dashboard_breakdowns()

        return Response({
            'kpis': {
                'total_mentors': total_mentors,
                'total_interns': total_interns,
                'active_interns': active_interns,
                'active_internships': active_internships,
                'completed_internships': completed_internships,
                'interns_without_mentors': interns_without_mentor,
                'total_projects_assigned': total_assignments,
                'completed_projects': completed_projects,
                'pending_projects': pending_projects,
                'overdue_projects': overdue_projects,
                'pending_certificate_approvals': pending_certificates,
                'approved_certificates': approved_certificates,
            },
            'pending_certificates': cert_serializer.data,
            **breakdowns,
        })


class HRMentorViewSet(viewsets.ModelViewSet):
    permission_classes = [IsHR]
    serializer_class = UserSerializer

    def get_queryset(self):
        return User.objects.filter(role=UserRole.MENTOR).order_by('-id')

    def create(self, request, *args, **kwargs):
        serializer = MentorCreateSerializer(data=request.data)
        if serializer.is_valid():
            mentor = serializer.save()
            return Response(UserSerializer(mentor).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class HRInternViewSet(viewsets.ModelViewSet):
    permission_classes = [IsHR]
    serializer_class = UserSerializer

    def get_queryset(self):
        ensure_default_departments_and_programs()
        qs = User.objects.filter(role=UserRole.INTERN).select_related(
            'assigned_mentor', 'department_ref', 'program', 'hr_contact'
        ).order_by('-id')
        search = (self.request.query_params.get('search') or '').strip()
        dept = (self.request.query_params.get('department') or '').strip()
        source_param = (self.request.query_params.get('source') or '').strip()
        course_param = (self.request.query_params.get('course') or '').strip()
        batch_param = (self.request.query_params.get('batch') or '').strip()
        status_param = (self.request.query_params.get('status') or '').strip()
        start_after = (self.request.query_params.get('start_date') or '').strip()
        end_before = (self.request.query_params.get('end_date') or '').strip()

        if search:
            qs = qs.filter(
                Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(username__icontains=search)
                | Q(email__icontains=search)
                | Q(intern_code__icontains=search)
                | Q(college__icontains=search)
                | Q(course__icontains=search)
                | Q(course_name__icontains=search)
                | Q(course_code__icontains=search)
                | Q(batch__icontains=search)
                | Q(department__icontains=search)
                | Q(source__icontains=search)
                | Q(internship_role__icontains=search)
            )
        if dept:
            if dept.isdigit():
                qs = qs.filter(department_ref_id=int(dept))
            else:
                qs = qs.filter(Q(department_ref__name__iexact=dept) | Q(department__iexact=dept))
        if source_param:
            qs = qs.filter(source__iexact=source_param)
        if course_param:
            qs = qs.filter(
                Q(course__icontains=course_param)
                | Q(course_name__icontains=course_param)
                | Q(course_code__iexact=course_param)
            )
        if batch_param:
            qs = qs.filter(batch__icontains=batch_param)
        if status_param:
            qs = qs.filter(intern_status__iexact=status_param)
        if start_after:
            qs = qs.filter(start_date__gte=start_after)
        if end_before:
            qs = qs.filter(end_date__lte=end_before)

        ordering_param = (self.request.query_params.get('ordering') or self.request.query_params.get('sort') or '').strip()
        allowed_sort = {
            'name': 'first_name',
            '-name': '-first_name',
            'first_name': 'first_name',
            '-first_name': '-first_name',
            'department': 'department',
            '-department': '-department',
            'source': 'source',
            '-source': '-source',
            'start_date': 'start_date',
            '-start_date': '-start_date',
            'status': 'intern_status',
            '-status': '-intern_status',
            'id': 'id',
            '-id': '-id',
        }
        if ordering_param in allowed_sort:
            qs = qs.order_by(allowed_sort[ordering_param])
        return qs

    def create(self, request, *args, **kwargs):
        # ADM-03: Admin cannot create Interns; only HR Manager creates Intern accounts
        if request.user.role == UserRole.ADMIN:
            return Response(
                {'detail': 'ADM-03: Administrators cannot create Intern accounts. Only HR Managers can register interns.'},
                status=status.HTTP_403_FORBIDDEN
            )
        ensure_default_departments_and_programs()
        serializer = InternCreateSerializer(data=request.data)
        if serializer.is_valid():
            intern = serializer.save(created_by=request.user)
            if not intern.hr_contact:
                intern.hr_contact = request.user
                intern.save(update_fields=['hr_contact'])

            record_activity_log(
                request.user, 'INTERN_CREATED', 'User (INTERN)', intern.id,
                {'username': intern.username, 'email': intern.email, 'department': intern.department, 'source': intern.source},
                request=request
            )

            # Send automated welcome notification & email via central domain event (Rule 8)
            dispatch_domain_event(
                DomainEventType.INTERN_REGISTERED,
                entity_id=f"intern:{intern.id}",
                recipients=[intern],
                title="Welcome to the Internship Portal!",
                message=(
                    f"Congratulations! Your internship account has been registered. "
                    f"Username: {intern.username}. Please change your temporary password on first login."
                ),
                link='/login',
            )
            data = UserSerializer(intern).data
            temp_pwd = getattr(intern, '_generated_temporary_password', '')
            data['generated_credentials'] = {
                'username': intern.username,
                'temporary_password': temp_pwd,
                'must_change_password': intern.must_change_password,
            }
            return Response(data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], url_path='preview-credentials')
    def preview_credentials(self, request):
        full_name = (
            request.data.get('full_name')
            or request.data.get('fullName')
            or f"{request.data.get('first_name', '')} {request.data.get('last_name', '')}"
        ).strip()
        course_name = (
            request.data.get('course_name')
            or request.data.get('courseName')
            or request.data.get('course')
            or ''
        ).strip()
        course_code = (
            request.data.get('course_code')
            or request.data.get('courseCode')
            or 'INT01'
        ).strip()

        if not full_name:
            return Response({'detail': 'Full Name is required to preview credentials.'}, status=status.HTTP_400_BAD_REQUEST)

        username = generate_unique_intern_username(full_name)
        temporary_password = generate_temporary_password(full_name, course_code)
        return Response({
            'full_name': full_name,
            'course_name': course_name,
            'course_code': course_code,
            'username': username,
            'temporary_password': temporary_password,
            'must_change_password': True,
        })

    @action(detail=True, methods=['post'], url_path='reset-password')
    def reset_password(self, request, pk=None):
        intern = self.get_object()
        full_name = f"{intern.first_name} {intern.last_name}".strip() or intern.username
        course_code = (
            request.data.get('course_code')
            or intern.course_code
            or 'INT01'
        ).strip()
        temp_password = generate_temporary_password(full_name, course_code)
        intern.set_password(temp_password)
        intern.must_change_password = True
        intern.save(update_fields=['password', 'must_change_password'])

        return Response({
            'status': 'password_reset',
            'username': intern.username,
            'temporary_password': temp_password,
            'must_change_password': True,
            'user': UserSerializer(intern).data,
        })

    @action(detail=True, methods=['post'], url_path='toggle-active')
    def toggle_active(self, request, pk=None):
        intern = self.get_object()
        requested = (request.data.get('status') or '').strip()
        if requested.lower() in ('active', 'inactive'):
            next_status = 'Active' if requested.lower() == 'active' else 'Inactive'
        else:
            next_status = 'Inactive' if intern.intern_status == 'Active' else 'Active'
        intern.intern_status = next_status
        intern.is_active_intern = next_status == 'Active'
        intern.save()
        return Response(UserSerializer(intern).data)

    @action(detail=True, methods=['post'], url_path='change-status')
    def change_status(self, request, pk=None):
        intern = self.get_object()
        new_status = (request.data.get('status') or '').strip()
        valid_map = {c[0].lower(): c[0] for c in InternStatusChoices.choices}
        if new_status.lower() not in valid_map:
            return Response(
                {'detail': f"Invalid status '{new_status}'. Choose from: {', '.join(valid_map.values())}"},
                status=status.HTTP_400_BAD_REQUEST
            )
        intern.intern_status = valid_map[new_status.lower()]
        intern.save()
        return Response(UserSerializer(intern).data)

    @action(detail=True, methods=['post'], url_path='assign-mentor')
    def assign_mentor(self, request, pk=None):
        intern = self.get_object()
        mentor_id = request.data.get('mentor_id')
        prev_mentor = intern.assigned_mentor

        if mentor_id:
            mentor = get_object_or_404(User, id=mentor_id, role=UserRole.MENTOR)
            action_name = 'MENTOR_REASSIGNED' if (prev_mentor and prev_mentor.id != mentor.id) else 'MENTOR_ASSIGNED'
            intern.assigned_mentor = mentor
            intern.save(update_fields=['assigned_mentor'])

            # Deactivate previous primary mentor assignment rows and record new MentorAssignment
            MentorAssignment.objects.filter(intern=intern, is_primary=True, active=True).exclude(mentor=mentor).update(
                active=False, revoked_at=timezone.now()
            )
            MentorAssignment.objects.update_or_create(
                intern=intern,
                mentor=mentor,
                is_primary=True,
                defaults={'assigned_by': request.user, 'active': True, 'revoked_at': None}
            )
            InternProfile.objects.filter(user=intern).update(assigned_mentor=mentor)
            Internship.objects.filter(intern=intern).update(mentor=mentor)
            InternshipPeriod.objects.filter(intern=intern, status='Not Started').update(assigned_mentor=mentor)

            record_activity_log(
                request.user, action_name, 'User (INTERN)', intern.id,
                {
                    'intern': intern.username,
                    'previous_mentor': prev_mentor.username if prev_mentor else None,
                    'new_mentor': mentor.username,
                },
                request=request
            )

            ev_type = (
                DomainEventType.MENTOR_REASSIGNED
                if (prev_mentor and prev_mentor.id != mentor.id)
                else DomainEventType.MENTOR_ASSIGNED
            )
            assign_ts_key = timezone.now().strftime('%Y%m%d%H%M%S')
            dispatch_domain_event(
                ev_type,
                entity_id=f"intern:{intern.id}:mentor:{mentor.id}",
                dedup_key=f"intern:{assign_ts_key}",
                recipients=[intern],
                title="Mentor Assigned" if ev_type == DomainEventType.MENTOR_ASSIGNED else "Mentor Reassigned",
                message=f"You have been assigned to mentor {mentor.get_full_name() or mentor.username}.",
                link='/intern/dashboard',
            )
            dispatch_domain_event(
                ev_type,
                entity_id=f"intern:{intern.id}:mentor:{mentor.id}",
                dedup_key=f"mentor:{assign_ts_key}",
                recipients=[mentor],
                title="New Intern Assigned",
                message=f"Intern {intern.get_full_name() or intern.username} has been assigned to you.",
                link='/mentor/interns',
            )
            if prev_mentor and prev_mentor.id != mentor.id:
                dispatch_domain_event(
                    DomainEventType.MENTOR_REASSIGNED,
                    entity_id=f"intern:{intern.id}:prev_mentor:{prev_mentor.id}",
                    dedup_key=assign_ts_key,
                    recipients=[prev_mentor],
                    title="Intern Reassigned",
                    message=(
                        f"Intern {intern.get_full_name() or intern.username} has been reassigned "
                        f"to {mentor.get_full_name() or mentor.username}."
                    ),
                    link='/mentor/interns',
                )
        else:
            intern.assigned_mentor = None
            intern.save(update_fields=['assigned_mentor'])
            MentorAssignment.objects.filter(intern=intern, is_primary=True, active=True).update(
                active=False, revoked_at=timezone.now()
            )
            InternProfile.objects.filter(user=intern).update(assigned_mentor=None)
            Internship.objects.filter(intern=intern).update(mentor=None)
            record_activity_log(
                request.user, 'MENTOR_UNASSIGNED', 'User (INTERN)', intern.id,
                {
                    'intern': intern.username,
                    'previous_mentor': prev_mentor.username if prev_mentor else None,
                },
                request=request
            )

        return Response(UserSerializer(intern).data)


class HRCertificatesViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsHR]
    serializer_class = CertificateSerializer

    def get_permissions(self):
        if self.action == 'download_pdf':
            return [permissions.IsAuthenticated()]
        return [IsHR()]

    def get_queryset(self):
        status_filter = self.request.query_params.get('status')
        queryset = Certificate.objects.all().select_related(
            'intern', 'approved_by', 'internship_period', 'completed_by_mentor'
        )
        if status_filter:
            queryset = queryset.filter(status=status_filter.upper())
        return queryset

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        cert = self.get_object()
        if cert.status == 'APPROVED':
            return Response({'detail': 'Certificate already approved.'}, status=status.HTTP_400_BAD_REQUEST)

        cert.status = 'APPROVED'
        cert.approved_by = request.user
        cert.approval_date = timezone.now()
        if not cert.start_date:
            cert.start_date = cert.internship_period.start_date if cert.internship_period else cert.intern.start_date
        if not cert.end_date:
            cert.end_date = cert.internship_period.end_date if cert.internship_period else cert.intern.end_date
        if not cert.completion_date:
            cert.completion_date = (
                cert.internship_period.completion_date
                if (cert.internship_period and cert.internship_period.completion_date)
                else timezone.now().date()
            )
        generate_certificate_pdf(cert)

        # Update linked CertificateRequest, InternshipPeriod, and Internship statuses
        CertificateRequest.objects.filter(certificate=cert).update(
            status=CertificateRequest.RequestStatus.APPROVED,
            reviewed_by_hr=request.user,
            reviewed_at=cert.approval_date,
        )
        if cert.internship_period:
            cert.internship_period.status = InternshipPeriod.PeriodStatus.CERTIFICATE_APPROVED
            cert.internship_period.save(update_fields=['status', 'updated_at'])
        else:
            Internship.objects.filter(intern=cert.intern).update(
                status=Internship.InternshipStatus.CERTIFICATE_APPROVED
            )

        record_activity_log(
            request.user, 'CERTIFICATE_APPROVED', 'Certificate', cert.id,
            {
                'intern': cert.intern.username,
                'certificate_number': cert.certificate_number,
                'period': cert.internship_period.period_title if cert.internship_period else 'Full Internship',
            },
            request=request
        )

        # Automated Email & In-Portal Notification (Rule 8 domain event)
        period_label = f" ({cert.internship_period.period_title})" if cert.internship_period else ""
        dispatch_domain_event(
            DomainEventType.CERTIFICATE_APPROVED,
            entity_id=f"certificate:{cert.id}",
            recipients=[cert.intern],
            title=f"Internship Completion Certificate Approved{period_label}!",
            message=(
                f"Congratulations {cert.intern.get_full_name() or cert.intern.username}! "
                f"Your internship certificate #{cert.certificate_number}{period_label} has been officially approved "
                f"by HR. You can now download your verified PDF certificate from the portal."
            ),
            link='/intern/certificate',
        )

        return Response(CertificateSerializer(cert).data)

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        cert = self.get_object()
        reason = request.data.get('reason', 'Requirements not fulfilled.')
        cert.status = 'REJECTED'
        cert.rejection_reason = reason
        cert.approved_by = request.user
        cert.approval_date = timezone.now()
        cert.save()

        CertificateRequest.objects.filter(certificate=cert).update(
            status=CertificateRequest.RequestStatus.REJECTED,
            rejection_reason=reason,
            reviewed_by_hr=request.user,
            reviewed_at=cert.approval_date,
        )
        if cert.internship_period:
            cert.internship_period.status = InternshipPeriod.PeriodStatus.CERTIFICATE_REJECTED
            cert.internship_period.save(update_fields=['status', 'updated_at'])
        else:
            Internship.objects.filter(intern=cert.intern).update(
                status=Internship.InternshipStatus.CERTIFICATE_REJECTED
            )

        record_activity_log(
            request.user, 'CERTIFICATE_REJECTED', 'Certificate', cert.id,
            {
                'intern': cert.intern.username,
                'reason': reason,
                'period': cert.internship_period.period_title if cert.internship_period else 'Full Internship',
            },
            request=request
        )

        dispatch_domain_event(
            DomainEventType.CERTIFICATE_REJECTED,
            entity_id=f"certificate:{cert.id}",
            recipients=[cert.intern],
            title="Certificate Request Update",
            message=f"Your certificate request was not approved. Reason: {reason}",
            link='/intern/certificate',
        )

        return Response(CertificateSerializer(cert).data)

    @action(detail=True, methods=['get'], url_path='download', permission_classes=[permissions.IsAuthenticated])
    def download_pdf(self, request, pk=None):
        cert = get_object_or_404(Certificate, pk=pk)
        user = request.user
        if user.role == UserRole.INTERN and cert.intern_id != user.id:
            return Response({'detail': 'You are only authorised to download your own certificate.'}, status=status.HTTP_403_FORBIDDEN)
        if user.role == UserRole.MENTOR:
            allowed_ids = get_authorized_owner_mentor_ids(user)
            if cert.intern.assigned_mentor_id not in allowed_ids:
                return Response({'detail': 'Access denied.'}, status=status.HTTP_403_FORBIDDEN)
        if cert.status != 'APPROVED' or not cert.certificate_file:
            return Response({'detail': 'Certificate PDF is only available after HR approval.'}, status=status.HTTP_400_BAD_REQUEST)

        cert.certificate_file.open('rb')
        pdf_bytes = cert.certificate_file.read()
        cert.certificate_file.close()
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="Certificate_{cert.certificate_number}.pdf"'
        return response


# --- Mentor Module ---

class MentorDashboardView(APIView):
    permission_classes = [IsMentor]

    def get(self, request):
        """
        Phase 8: Mentor dashboard strictly scoped to the mentor's own assigned interns.
        """
        mentor = request.user
        today = timezone.localdate(timezone.now())

        assigned_interns_qs = User.objects.filter(role=UserRole.INTERN, assigned_mentor=mentor)
        assigned_intern_ids = list(assigned_interns_qs.values_list('id', flat=True))
        total_assigned_interns = len(assigned_intern_ids)
        active_interns = assigned_interns_qs.filter(is_active_intern=True).count()

        assignments_qs = ProjectAssignment.objects.filter(intern_id__in=assigned_intern_ids)
        total_projects_assigned = assignments_qs.count()
        completed_projects = assignments_qs.filter(status=ProjectAssignmentStatus.COMPLETED).count()
        pending_projects = assignments_qs.filter(
            status__in=[
                ProjectAssignmentStatus.ASSIGNED,
                ProjectAssignmentStatus.IN_PROGRESS,
                ProjectAssignmentStatus.UNDER_REVIEW,
                ProjectAssignmentStatus.REVISION_REQUIRED,
            ]
        ).count()
        overdue_projects = assignments_qs.filter(status=ProjectAssignmentStatus.OVERDUE).count()
        pending_corrections = assignments_qs.filter(status=ProjectAssignmentStatus.REVISION_REQUIRED).count()
        resubmission_reviews = assignments_qs.filter(status=ProjectAssignmentStatus.RESUBMITTED).count()
        awaiting_eval = assignments_qs.filter(
            status__in=[ProjectAssignmentStatus.SUBMITTED, ProjectAssignmentStatus.RESUBMITTED]
        ).count()

        pending_extensions = ExtensionRequest.objects.filter(
            intern_id__in=assigned_intern_ids,
            status=ExtensionRequest.RequestStatus.PENDING,
        ).count()

        upcoming_presentations = PresentationSchedule.objects.filter(
            intern_id__in=assigned_intern_ids,
            presentation_date__gte=today,
            status__in=['SCHEDULED', 'RESCHEDULED']
        ).count()

        completed_internships = Certificate.objects.filter(
            intern_id__in=assigned_intern_ids,
            status__in=['PENDING', 'APPROVED']
        ).count()

        # Scoped Department, Source & Intern-wise progress (MEN-02)
        dept_map = {}
        source_map = {}
        all_scoped_assignments = list(assignments_qs.values('intern_id', 'status', 'score'))
        assign_by_intern = {}
        for row in all_scoped_assignments:
            assign_by_intern.setdefault(row['intern_id'], []).append(row)

        periods_by_intern = {}
        for prd in InternshipPeriod.objects.filter(intern_id__in=assigned_intern_ids).order_by('period_number'):
            periods_by_intern.setdefault(prd.intern_id, []).append(prd)

        intern_progress = []
        for intr in assigned_interns_qs.order_by('first_name', 'username'):
            d = (intr.department or 'Other').strip() or 'Other'
            dept_map.setdefault(d, {'department': d, 'intern_count': 0})['intern_count'] += 1
            s = (intr.source or 'Direct DatGUC').strip() or 'Direct DatGUC'
            source_map.setdefault(s, {'source': s, 'intern_count': 0})['intern_count'] += 1

            i_assigns = assign_by_intern.get(intr.id, [])
            i_total = len(i_assigns)
            i_done = sum(1 for a in i_assigns if a['status'] == ProjectAssignmentStatus.COMPLETED)
            i_overdue = sum(1 for a in i_assigns if a['status'] == ProjectAssignmentStatus.OVERDUE)
            i_rev = sum(1 for a in i_assigns if a['status'] == ProjectAssignmentStatus.REVISION_REQUIRED)
            i_resub = sum(1 for a in i_assigns if a['status'] == ProjectAssignmentStatus.RESUBMITTED)
            scores = [a['score'] for a in i_assigns if a['score'] is not None]
            avg_sc = round(sum(scores) / len(scores), 1) if scores else None

            i_periods = periods_by_intern.get(intr.id, [])
            completed_prds = sum(
                1 for p in i_periods if p.status in ('Completed', 'Certificate Pending', 'Certificate Approved')
            )
            if i_periods:
                if completed_prds == len(i_periods):
                    overall_status = i_periods[-1].status
                elif completed_prds > 0:
                    overall_status = f"{completed_prds}/{len(i_periods)} Periods Completed"
                else:
                    overall_status = i_periods[0].status
            else:
                overall_status = 'Ongoing' if intr.is_active_intern else 'Completed'

            intern_progress.append({
                'intern_id': intr.id,
                'intern_name': intr.get_full_name() or intr.username,
                'email': intr.email,
                'department': d,
                'source': s,
                'total_assigned': i_total,
                'completed_projects': i_done,
                'overdue_projects': i_overdue,
                'pending_corrections': i_rev,
                'resubmission_reviews': i_resub,
                'average_score': avg_sc,
                'completion_rate': round((i_done / i_total) * 100, 1) if i_total else 0.0,
                'internship_status': overall_status,
            })

        status_breakdown = [
            {'name': 'Completed', 'value': completed_projects},
            {'name': 'Awaiting Evaluation', 'value': awaiting_eval},
            {
                'name': 'In Progress / Assigned',
                'value': assignments_qs.filter(
                    status__in=[ProjectAssignmentStatus.ASSIGNED, ProjectAssignmentStatus.IN_PROGRESS]
                ).count(),
            },
            {
                'name': 'Revision Required',
                'value': pending_corrections,
            },
            {'name': 'Overdue', 'value': overdue_projects},
        ]

        # Scoped Today's Attendance Summary (mentor's own interns + own punch status)
        scoped_att_today = StaffAttendance.objects.filter(date=today, user_id__in=assigned_intern_ids)
        interns_present_today = scoped_att_today.values('user_id').distinct().count()
        mentor_active_session = StaffAttendance.objects.filter(user=mentor, punch_out_time__isnull=True).exists()

        return Response({
            'kpis': {
                'total_assigned_interns': total_assigned_interns,
                'active_interns': active_interns,
                'total_projects_assigned': total_projects_assigned,
                'completed_projects': completed_projects,
                'pending_projects': pending_projects,
                'overdue_projects': overdue_projects,
                'projects_awaiting_evaluation': awaiting_eval,
                'pending_corrections': pending_corrections,
                'resubmission_reviews': resubmission_reviews,
                'pending_extensions': pending_extensions,
                'upcoming_presentations': upcoming_presentations,
                'completed_internships': completed_internships,
            },
            'intern_progress': intern_progress,
            'department_breakdown': sorted(dept_map.values(), key=lambda x: (-x['intern_count'], x['department'])),
            'source_breakdown': sorted(source_map.values(), key=lambda x: (-x['intern_count'], x['source'])),
            'status_breakdown': status_breakdown,
            'completion_stats': {
                'assignments_total': total_projects_assigned,
                'assignments_completed': completed_projects,
                'assignments_completion_rate': round((completed_projects / total_projects_assigned) * 100, 1) if total_projects_assigned else 0.0,
            },
            'attendance_today': {
                'date': today.isoformat(),
                'interns_present_today': interns_present_today,
                'interns_total': total_assigned_interns,
                'interns_not_punched_in': max(0, total_assigned_interns - interns_present_today),
                'mentor_punched_in': mentor_active_session,
            },
        })


def get_authorized_owner_mentor_ids(mentor_user):
    """
    Returns the set of mentor IDs whose interns `mentor_user` is authorised to view
    (the mentor's own ID plus any active cross-mentor access grants where mentor_user is grantee).
    """
    ids = {mentor_user.id}
    granted = MentorAssignment.objects.filter(
        mentor=mentor_user,
        is_cross_mentor_grant=True,
        active=True,
        owner_mentor__isnull=False,
    ).values_list('owner_mentor_id', flat=True)
    ids.update(granted)
    return ids


def calculate_default_due_date(assigned_date_obj, project):
    """
    MEN-16: Default due date = assigned_date + project duration (days / weeks / months).
    """
    from dateutil.relativedelta import relativedelta
    val = max(1, int(getattr(project, 'duration_value', 1) or 1))
    unit = str(getattr(project, 'duration_unit', 'MONTHS') or 'MONTHS').upper()
    if unit == 'DAYS':
        return assigned_date_obj + timedelta(days=val)
    if unit == 'WEEKS':
        return assigned_date_obj + timedelta(weeks=val)
    return assigned_date_obj + relativedelta(months=val) - timedelta(days=1)


VALID_ASSIGNMENT_STATUS_TRANSITIONS = {
    ProjectAssignmentStatus.ASSIGNED: {
        ProjectAssignmentStatus.IN_PROGRESS,
        ProjectAssignmentStatus.SUBMITTED,
        ProjectAssignmentStatus.OVERDUE,
    },
    ProjectAssignmentStatus.IN_PROGRESS: {
        ProjectAssignmentStatus.SUBMITTED,
        ProjectAssignmentStatus.OVERDUE,
    },
    ProjectAssignmentStatus.SUBMITTED: {
        ProjectAssignmentStatus.UNDER_REVIEW,
        ProjectAssignmentStatus.COMPLETED,
        ProjectAssignmentStatus.REVISION_REQUIRED,
    },
    ProjectAssignmentStatus.UNDER_REVIEW: {
        ProjectAssignmentStatus.COMPLETED,
        ProjectAssignmentStatus.REVISION_REQUIRED,
    },
    ProjectAssignmentStatus.REVISION_REQUIRED: {
        ProjectAssignmentStatus.IN_PROGRESS,
        ProjectAssignmentStatus.RESUBMITTED,
        ProjectAssignmentStatus.OVERDUE,
    },
    ProjectAssignmentStatus.RESUBMITTED: {
        ProjectAssignmentStatus.UNDER_REVIEW,
        ProjectAssignmentStatus.COMPLETED,
        ProjectAssignmentStatus.REVISION_REQUIRED,
    },
    ProjectAssignmentStatus.OVERDUE: {
        ProjectAssignmentStatus.IN_PROGRESS,
        ProjectAssignmentStatus.SUBMITTED,
        ProjectAssignmentStatus.RESUBMITTED,
    },
    ProjectAssignmentStatus.COMPLETED: set(),
}


class MentorProjectsViewSet(viewsets.ModelViewSet):
    permission_classes = [IsHROrMentor]
    serializer_class = ProjectSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        qs = Project.objects.all().order_by('-created_at')
        dept = (self.request.query_params.get('department') or '').strip()
        if dept:
            qs = qs.filter(department__iexact=dept)
        return qs

    def perform_create(self, serializer):
        proj = serializer.save(created_by=self.request.user)
        record_activity_log(
            self.request.user, 'PROJECT_CREATED', 'Project', proj.id,
            {
                'title': proj.title,
                'duration_value': proj.duration_value,
                'duration_unit': proj.duration_unit,
                'project_duration': proj.project_duration,
            },
            request=self.request
        )

    def update(self, request, *args, **kwargs):
        proj = self.get_object()
        # Mentors edit only their own projects
        if request.user.role == UserRole.MENTOR and proj.created_by_id != request.user.id:
            return Response(
                {'detail': 'Mentors can only edit their own projects.'},
                status=status.HTTP_403_FORBIDDEN
            )
        res = super().update(request, *args, **kwargs)
        record_activity_log(
            request.user, 'PROJECT_UPDATED', 'Project', proj.id,
            {'title': proj.title},
            request=request
        )
        return res

    def destroy(self, request, *args, **kwargs):
        proj = self.get_object()
        if request.user.role == UserRole.MENTOR and proj.created_by_id != request.user.id:
            return Response(
                {'detail': 'Mentors can only delete their own projects.'},
                status=status.HTTP_403_FORBIDDEN
            )
        record_activity_log(
            request.user, 'PROJECT_DELETED', 'Project', proj.id,
            {'title': proj.title},
            request=request
        )
        return super().destroy(request, *args, **kwargs)


class MentorInternsView(APIView):
    permission_classes = [IsMentor]

    def get(self, request, pk=None):
        mentor = request.user
        allowed_mentor_ids = get_authorized_owner_mentor_ids(mentor)
        if pk:
            # View individual intern profile (MEN-11 & MEN-12)
            intern = get_object_or_404(User, id=pk, role=UserRole.INTERN)
            if request.user.role != UserRole.ADMIN and intern.assigned_mentor_id not in allowed_mentor_ids:
                return Response({'detail': 'Access denied to this intern profile.'}, status=status.HTTP_403_FORBIDDEN)

            if not intern.internship_periods.exists():
                allocate_internship_periods_for_intern(intern)

            assignments = ProjectAssignment.objects.filter(intern=intern).select_related('project', 'internship_period')
            presentations = PresentationSchedule.objects.filter(intern=intern).select_related('project')
            certificates = Certificate.objects.filter(intern=intern).select_related('internship_period', 'completed_by_mentor').order_by('-request_date')
            certificate = certificates.first()
            periods = InternshipPeriod.objects.filter(intern=intern).order_by('period_number')
            notes = MentorNote.objects.filter(intern=intern).select_related('mentor').order_by('-note_date', '-created_at')

            notes_data = MentorNoteSerializer(notes, many=True).data
            return Response({
                'intern': UserSerializer(intern).data,
                'periods': InternshipPeriodSerializer(periods, many=True).data,
                'assignments': ProjectAssignmentSerializer(assignments, many=True).data,
                'presentations': PresentationScheduleSerializer(presentations, many=True).data,
                'certificate': CertificateSerializer(certificate).data if certificate else None,
                'certificates': CertificateSerializer(certificates, many=True).data,
                'mentor_notes': notes_data,
                'notes': notes_data,
            })
        else:
            # List all assigned interns (plus Admin-authorised cross-mentor grants)
            if request.user.role == UserRole.ADMIN:
                interns = User.objects.filter(role=UserRole.INTERN)
            else:
                interns = User.objects.filter(role=UserRole.INTERN, assigned_mentor_id__in=allowed_mentor_ids)
            for intr in interns:
                if not intr.internship_periods.exists():
                    allocate_internship_periods_for_intern(intr)
            return Response(UserSerializer(interns, many=True).data)

    def post(self, request, pk=None):
        """
        Phase 5 (Rule 3 & Rule 5): Mentor explicitly marks an internship (or specific 1-month
        InternshipPeriod for BEAT Data Analytics interns) completed, records start/end/completion
        dates and approving mentor, and idempotently creates a CertificateRequest for HR.
        """
        intern = get_object_or_404(User, id=pk, role=UserRole.INTERN)
        allowed_mentor_ids = get_authorized_owner_mentor_ids(request.user)
        if request.user.role != UserRole.ADMIN and intern.assigned_mentor_id not in allowed_mentor_ids:
            return Response({'detail': 'Access denied.'}, status=status.HTTP_403_FORBIDDEN)

        if not intern.internship_periods.exists():
            allocate_internship_periods_for_intern(intern)

        period_id = request.data.get('period_id') or request.data.get('internship_period')
        period = None
        if period_id:
            period = get_object_or_404(InternshipPeriod, id=period_id, intern=intern)

        return complete_internship_or_period_for_mentor(request, intern, period=period)


def complete_internship_or_period_for_mentor(request, intern, period=None):
    """
    Shared helper for Mentor completion of either a specific 1-month InternshipPeriod (BEAT 4-month)
    or an overall single Internship, enforcing duplicate prevention and creating Certificate + CertificateRequest.
    """
    today = timezone.now().date()
    internship_obj = Internship.objects.filter(intern=intern).order_by('-id').first()

    if period is not None:
        existing = Certificate.objects.filter(
            intern=intern,
            internship_period=period,
            status__in=['PENDING', 'APPROVED']
        ).first()
        if existing:
            return Response(
                {'detail': f'Certificate request for {period.period_title} is already {existing.status.lower()}.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        period.completion_date = today
        period.completed_by_mentor = request.user
        period.progress_percentage = 100
        # Transition through Completed -> Certificate Pending
        period.status = InternshipPeriod.PeriodStatus.CERTIFICATE_PENDING
        period.save(update_fields=['completion_date', 'completed_by_mentor', 'progress_percentage', 'status', 'updated_at'])

        cert = Certificate.objects.create(
            intern=intern,
            internship_period=period,
            completed_by_mentor=request.user,
            start_date=period.start_date,
            end_date=period.end_date,
            completion_date=today,
            status='PENDING',
        )
        CertificateRequest.objects.update_or_create(
            internship_period=period,
            defaults={
                'internship': internship_obj,
                'intern': intern,
                'requested_by_mentor': request.user,
                'certificate': cert,
                'status': CertificateRequest.RequestStatus.PENDING,
                'rejection_reason': '',
            }
        )

        record_activity_log(
            request.user, 'INTERNSHIP_PERIOD_COMPLETED', 'InternshipPeriod', period.id,
            {
                'intern': intern.username,
                'period_number': period.period_number,
                'period_title': period.period_title,
                'start_date': str(period.start_date),
                'end_date': str(period.end_date),
                'completion_date': str(today),
                'certificate_id': cert.id,
            },
            request=request
        )
    else:
        existing = Certificate.objects.filter(
            intern=intern,
            internship_period__isnull=True,
            status__in=['PENDING', 'APPROVED']
        ).first()
        if existing:
            return Response(
                {'detail': f'Certificate request already {existing.status.lower()}.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        start_dt = (internship_obj.start_date if internship_obj and internship_obj.start_date else intern.start_date)
        end_dt = (internship_obj.end_date if internship_obj and internship_obj.end_date else intern.end_date)

        if internship_obj:
            internship_obj.completed_at = timezone.now()
            internship_obj.completed_by = request.user
            internship_obj.status = Internship.InternshipStatus.CERTIFICATE_PENDING
            internship_obj.save(update_fields=['completed_at', 'completed_by', 'status', 'updated_at'])

        # If the intern has a single period, mark it Certificate Pending as well
        single_periods = list(InternshipPeriod.objects.filter(intern=intern))
        if len(single_periods) == 1:
            sp = single_periods[0]
            sp.completion_date = today
            sp.completed_by_mentor = request.user
            sp.progress_percentage = 100
            sp.status = InternshipPeriod.PeriodStatus.CERTIFICATE_PENDING
            sp.save(update_fields=['completion_date', 'completed_by_mentor', 'progress_percentage', 'status', 'updated_at'])

        cert = Certificate.objects.create(
            intern=intern,
            completed_by_mentor=request.user,
            start_date=start_dt,
            end_date=end_dt,
            completion_date=today,
            status='PENDING',
        )
        CertificateRequest.objects.create(
            internship=internship_obj,
            intern=intern,
            requested_by_mentor=request.user,
            certificate=cert,
            status=CertificateRequest.RequestStatus.PENDING,
        )

        record_activity_log(
            request.user, 'INTERNSHIP_COMPLETED', 'Internship', internship_obj.id if internship_obj else intern.id,
            {
                'intern': intern.username,
                'start_date': str(start_dt),
                'end_date': str(end_dt),
                'completion_date': str(today),
                'certificate_id': cert.id,
            },
            request=request
        )

    period_suffix = f" ({period.period_title})" if period else ""
    dispatch_domain_event(
        DomainEventType.INTERNSHIP_COMPLETED,
        entity_id=f"certificate:{cert.id}",
        recipients=User.objects.filter(role__in=[UserRole.HR, UserRole.ADMIN]),
        title=f"Internship Completed & Certificate Pending{period_suffix}: {intern.get_full_name() or intern.username}",
        message=(
            f"Mentor {request.user.get_full_name() or request.user.username} marked "
            f"{intern.get_full_name() or intern.username}'s internship{period_suffix} completed."
        ),
        link='/hr/certificates',
    )
    return Response(CertificateSerializer(cert).data, status=status.HTTP_201_CREATED)


class MentorInternNotesView(APIView):
    """
    Rule 6: Mentor notes are individual dated records; never overwritten.
    """
    permission_classes = [IsMentor]

    def get(self, request, pk):
        intern = get_object_or_404(User, id=pk, role=UserRole.INTERN)
        allowed_ids = get_authorized_owner_mentor_ids(request.user)
        if request.user.role != UserRole.ADMIN and intern.assigned_mentor_id not in allowed_ids:
            return Response({'detail': 'Access denied.'}, status=status.HTTP_403_FORBIDDEN)
        notes = MentorNote.objects.filter(intern=intern).select_related('mentor').order_by('-note_date', '-created_at')
        return Response(MentorNoteSerializer(notes, many=True).data)

    def post(self, request, pk):
        from .intern_import_service import parse_flexible_date
        intern = get_object_or_404(User, id=pk, role=UserRole.INTERN)
        allowed_ids = get_authorized_owner_mentor_ids(request.user)
        if request.user.role != UserRole.ADMIN and intern.assigned_mentor_id not in allowed_ids:
            return Response({'detail': 'Access denied.'}, status=status.HTTP_403_FORBIDDEN)

        content = (request.data.get('content') or request.data.get('note') or '').strip()
        if not content:
            return Response({'detail': 'Note content is required.'}, status=status.HTTP_400_BAD_REQUEST)

        raw_date = request.data.get('note_date')
        note_date = parse_flexible_date(raw_date) if raw_date else timezone.now().date()
        assignment_id = request.data.get('assignment')
        assignment_obj = ProjectAssignment.objects.filter(id=assignment_id, intern=intern).first() if assignment_id else None
        internship_obj = Internship.objects.filter(intern=intern).first()

        note = MentorNote.objects.create(
            intern=intern,
            mentor=request.user,
            internship=internship_obj,
            assignment=assignment_obj,
            note_date=note_date,
            content=content,
        )
        record_activity_log(
            request.user, 'MENTOR_NOTE_ADDED', 'MentorNote', note.id,
            {'intern': intern.username, 'note_date': str(note_date)},
            request=request
        )
        dispatch_domain_event(
            DomainEventType.MENTOR_NOTE_ADDED,
            entity_id=f"mentor_note:{note.id}",
            recipients=[intern],
            title=f"New Mentor Note from {request.user.get_full_name() or request.user.username}",
            message=f"Your mentor added a dated observation ({note_date}): {content}",
            link='/intern/dashboard',
        )
        return Response(MentorNoteSerializer(note).data, status=status.HTTP_201_CREATED)


class MentorAssignmentsViewSet(viewsets.ModelViewSet):
    permission_classes = [IsMentor]
    serializer_class = ProjectAssignmentSerializer

    def get_queryset(self):
        mentor = self.request.user
        base_qs = ProjectAssignment.objects.select_related(
            'project', 'project__created_by', 'intern', 'mentor', 'internship_period'
        ).prefetch_related(
            'project__assignments',
            'submissions__submitted_by',
            'evaluations__evaluated_by',
            'evaluations__submission',
        )
        if mentor.role == UserRole.ADMIN:
            return base_qs.all()
        allowed_ids = get_authorized_owner_mentor_ids(mentor)
        return base_qs.filter(
            Q(mentor=mentor) | Q(intern__assigned_mentor_id__in=allowed_ids)
        )

    def create(self, request, *args, **kwargs):
        from .intern_import_service import parse_flexible_date
        project_id = request.data.get('project')
        intern_id = request.data.get('intern')
        period_id = request.data.get('internship_period') or request.data.get('period')
        raw_assigned = request.data.get('assigned_date')
        raw_due = request.data.get('due_date')

        project = get_object_or_404(Project, id=project_id)
        intern = get_object_or_404(User, id=intern_id, role=UserRole.INTERN)
        allowed_ids = get_authorized_owner_mentor_ids(request.user)
        if request.user.role != UserRole.ADMIN and intern.assigned_mentor_id not in allowed_ids:
            return Response(
                {'detail': 'Mentors may assign projects only to their own assigned interns (or cross-mentor authorised interns).'},
                status=status.HTTP_403_FORBIDDEN
            )

        assigned_date = parse_flexible_date(raw_assigned) if raw_assigned else timezone.now().date()
        due_date = parse_flexible_date(raw_due) if raw_due else calculate_default_due_date(assigned_date, project)

        if due_date < assigned_date:
            return Response(
                {'detail': 'Due date cannot be earlier than the assigned date.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        period_obj = None
        if period_id:
            period_obj = get_object_or_404(InternshipPeriod, id=period_id, intern=intern)
            # MEN-16: Validate assigned_date and due_date against the internship period boundaries
            if assigned_date < period_obj.start_date or due_date > period_obj.end_date:
                return Response(
                    {
                        'detail': (
                            f"MEN-16: Assignment dates ({assigned_date} to {due_date}) must fall within "
                            f"{period_obj.period_title} ({period_obj.start_date} to {period_obj.end_date})."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

        assignment = ProjectAssignment.objects.create(
            project=project,
            intern=intern,
            mentor=request.user,
            internship_period=period_obj,
            assigned_date=assigned_date,
            due_date=due_date,
            status=ProjectAssignmentStatus.ASSIGNED
        )

        if period_obj:
            if not period_obj.assigned_project_id:
                period_obj.assigned_project = project
            if period_obj.status == 'Not Started':
                period_obj.status = 'Ongoing'
            period_obj.save()

        record_activity_log(
            request.user, 'PROJECT_ASSIGNED', 'ProjectAssignment', assignment.id,
            {
                'project': project.title,
                'intern': intern.username,
                'assigned_date': str(assigned_date),
                'due_date': str(due_date),
                'period': period_obj.period_title if period_obj else None,
            },
            request=request
        )

        # Automated Email & Notification for new project assignment
        dispatch_domain_event(
            DomainEventType.PROJECT_ASSIGNED,
            entity_id=f"assignment:{assignment.id}",
            recipients=[intern],
            title=f"New Project Assigned: {project.title}",
            message=(
                f"You have been assigned a new project '{project.title}'. "
                f"Assigned Date: {assigned_date}. Due Date: {due_date}. "
                f"Check project guidelines and datasets in the portal."
            ),
            link='/intern/projects',
        )

        return Response(ProjectAssignmentSerializer(assignment).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='transition-status')
    def transition_status(self, request, pk=None):
        """
        Phase 3 Status Engine: Validates and applies controlled transitions across the 8 assignment statuses.
        """
        assignment = self.get_object()
        next_status = (request.data.get('status') or '').strip().upper()
        valid_choices = set(ProjectAssignmentStatus.values)
        if next_status not in valid_choices:
            return Response(
                {'detail': f"Invalid status '{next_status}'."},
                status=status.HTTP_400_BAD_REQUEST
            )

        current_status = assignment.status
        allowed_next = VALID_ASSIGNMENT_STATUS_TRANSITIONS.get(current_status, set())
        if next_status != current_status and next_status not in allowed_next:
            return Response(
                {
                    'detail': (
                        f"Invalid status transition from '{current_status}' to '{next_status}'. "
                        f"Allowed transitions: {sorted(list(allowed_next))}"
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        assignment.status = next_status
        assignment.save(update_fields=['status', 'updated_at'])
        record_activity_log(
            request.user, 'ASSIGNMENT_STATUS_CHANGED', 'ProjectAssignment', assignment.id,
            {'from': current_status, 'to': next_status},
            request=request
        )
        return Response(ProjectAssignmentSerializer(assignment).data)

    @action(detail=True, methods=['post'])
    def evaluate(self, request, pk=None):
        assignment = self.get_object()
        score = request.data.get('score')
        notes = request.data.get('evaluation_notes') or request.data.get('feedback') or ''
        mark_completed = bool(request.data.get('mark_completed', False))
        request_revision = bool(request.data.get('request_revision', False))

        numeric_score = None
        if score is not None and score != '':
            try:
                numeric_score = float(score)
            except (TypeError, ValueError):
                return Response({'detail': 'Score must be a valid number between 0 and 100.'}, status=status.HTTP_400_BAD_REQUEST)
            if numeric_score < 0 or numeric_score > 100:
                return Response({'detail': 'Score must be between 0 and 100.'}, status=status.HTTP_400_BAD_REQUEST)
            assignment.score = numeric_score
        assignment.evaluation_notes = notes
        assignment.evaluated_at = timezone.now()

        if mark_completed:
            assignment.status = ProjectAssignmentStatus.COMPLETED
            decision_val = Evaluation.EvaluationDecision.COMPLETED
            action_name = 'ASSIGNMENT_EVALUATED_COMPLETED'
        elif request_revision:
            if not str(notes).strip():
                return Response(
                    {'detail': 'Feedback is required when requesting corrections.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            assignment.status = ProjectAssignmentStatus.REVISION_REQUIRED
            decision_val = Evaluation.EvaluationDecision.REVISION_REQUIRED
            action_name = 'ASSIGNMENT_REVISION_REQUESTED'
        else:
            assignment.status = ProjectAssignmentStatus.UNDER_REVIEW
            decision_val = Evaluation.EvaluationDecision.REVISION_REQUIRED
            action_name = 'ASSIGNMENT_EVALUATED'

        assignment.save()

        # Rule 1 & Rule 2: Record immutable Evaluation linked to the latest Submission version
        latest_sub = Submission.objects.filter(assignment=assignment).order_by('-version').first()
        Evaluation.objects.create(
            assignment=assignment,
            submission=latest_sub,
            evaluated_by=request.user,
            score=numeric_score if numeric_score is not None else (assignment.score or 0),
            feedback=notes,
            decision=decision_val,
        )

        # If linked to an InternshipPeriod and marked completed, sync period score & progress
        if assignment.internship_period and mark_completed:
            prd = assignment.internship_period
            if numeric_score is not None:
                prd.evaluation_score = numeric_score
            if notes:
                prd.evaluation_feedback = notes
            prd.progress_percentage = 100
            prd.save()

        record_activity_log(
            request.user, action_name, 'ProjectAssignment', assignment.id,
            {
                'project': assignment.project.title,
                'intern': assignment.intern.username,
                'score': numeric_score,
                'status': assignment.status,
                'submission_version': latest_sub.version if latest_sub else None,
            },
            request=request
        )

        # Notify Intern
        eval_event_type = (
            DomainEventType.EVALUATION_COMPLETED if mark_completed else DomainEventType.REVISION_REQUIRED
        )
        dispatch_domain_event(
            eval_event_type,
            entity_id=f"assignment:{assignment.id}",
            dedup_key=timezone.now().strftime('%Y%m%d%H%M%S%f'),
            recipients=[assignment.intern],
            title=f"Project Evaluation: {assignment.project.title}",
            message=(
                f"Your mentor evaluated '{assignment.project.title}'. "
                f"Status: {assignment.get_status_display()}. "
                f"Score: {assignment.score if assignment.score is not None else 'N/A'}/100. "
                f"Feedback: {notes or 'No remarks provided.'}"
            ),
            link='/intern/projects',
        )

        if hasattr(assignment, '_prefetched_objects_cache'):
            assignment._prefetched_objects_cache.clear()
        return Response(ProjectAssignmentSerializer(assignment).data)


class MentorExtensionRequestsViewSet(viewsets.ModelViewSet):
    permission_classes = [IsMentor]
    serializer_class = ExtensionRequestSerializer

    def get_queryset(self):
        mentor = self.request.user
        if mentor.role == UserRole.ADMIN:
            return ExtensionRequest.objects.all().select_related('assignment', 'intern')
        return ExtensionRequest.objects.filter(assignment__mentor=mentor).select_related('assignment', 'intern')

    @action(detail=True, methods=['post'])
    def respond(self, request, pk=None):
        ext_req = self.get_object()
        action_type = (request.data.get('status') or '').upper()  # 'APPROVED' or 'REJECTED'
        mentor_notes = request.data.get('mentor_notes', '')
        revised_due_date = request.data.get('revised_due_date') or ext_req.requested_date

        if action_type == 'APPROVED':
            ext_req.status = ExtensionRequest.RequestStatus.APPROVED
            ext_req.assignment.due_date = revised_due_date
            if ext_req.assignment.status == ProjectAssignmentStatus.OVERDUE:
                ext_req.assignment.status = ProjectAssignmentStatus.IN_PROGRESS
            ext_req.assignment.save(update_fields=['due_date', 'status'])
        else:
            ext_req.status = ExtensionRequest.RequestStatus.REJECTED

        ext_req.mentor_notes = mentor_notes
        ext_req.reviewed_at = timezone.now()
        ext_req.save()

        record_activity_log(
            request.user,
            f"EXTENSION_REQUEST_{ext_req.status}",
            'ExtensionRequest',
            ext_req.id,
            {
                'assignment_id': ext_req.assignment_id,
                'intern': ext_req.intern.username,
                'new_due_date': str(ext_req.assignment.due_date),
                'status': ext_req.status,
            },
            request=request
        )

        dispatch_domain_event(
            DomainEventType.EXTENSION_APPROVED if ext_req.status == 'APPROVED' else DomainEventType.EXTENSION_REJECTED,
            entity_id=f"extension:{ext_req.id}",
            recipients=[ext_req.intern],
            title=f"Extension Request {ext_req.get_status_display()}",
            message=(
                f"Your due date extension request for '{ext_req.assignment.project.title}' "
                f"has been {ext_req.get_status_display().lower()}. "
                f"{'New Due Date: ' + str(ext_req.assignment.due_date) if ext_req.status == 'APPROVED' else ''} "
                f"Notes: {mentor_notes}"
            ),
            link='/intern/projects',
        )

        return Response(ExtensionRequestSerializer(ext_req).data)


class MentorPresentationsViewSet(viewsets.ModelViewSet):
    permission_classes = [IsMentor]
    serializer_class = PresentationScheduleSerializer

    def get_queryset(self):
        mentor = self.request.user
        if mentor.role == UserRole.ADMIN:
            return PresentationSchedule.objects.all().select_related('project', 'intern', 'mentor')
        return PresentationSchedule.objects.filter(mentor=mentor).select_related('project', 'intern', 'mentor')

    def perform_create(self, serializer):
        pres_date = serializer.validated_data.get('presentation_date')
        meet_link = (serializer.validated_data.get('google_meet_link') or '').strip()
        today = timezone.localdate(timezone.now())
        if pres_date and pres_date < today:
            raise serializers.ValidationError({'presentation_date': 'Presentation date cannot be in the past.'})
        if meet_link and not (meet_link.startswith('https://') or meet_link.startswith('http://')):
            raise serializers.ValidationError({'google_meet_link': 'Meeting link must be a valid http(s) URL.'})
        pres = serializer.save(mentor=self.request.user)
        record_activity_log(
            self.request.user, 'PRESENTATION_SCHEDULED', 'PresentationSchedule', pres.id,
            {
                'project': pres.project.title,
                'intern': pres.intern.username,
                'date': str(pres.presentation_date),
                'time': str(pres.presentation_time),
                'status': pres.status,
            },
            request=self.request
        )
        dispatch_domain_event(
            DomainEventType.PRESENTATION_SCHEDULED,
            entity_id=f"presentation:{pres.id}",
            recipients=[pres.intern],
            title=f"Presentation Scheduled: {pres.project.title}",
            message=(
                f"A presentation for '{pres.project.title}' has been scheduled for "
                f"{pres.presentation_date} at {pres.presentation_time}. "
                f"Google Meet Link: {pres.google_meet_link}"
            ),
            link='/intern/presentations',
        )

    def perform_update(self, serializer):
        pres = serializer.save()
        record_activity_log(
            self.request.user, f"PRESENTATION_{pres.status}", 'PresentationSchedule', pres.id,
            {
                'project': pres.project.title,
                'intern': pres.intern.username,
                'date': str(pres.presentation_date),
                'time': str(pres.presentation_time),
                'status': pres.status,
            },
            request=self.request
        )
        pres_event = (
            DomainEventType.PRESENTATION_CANCELLED
            if pres.status == 'CANCELLED'
            else DomainEventType.PRESENTATION_RESCHEDULED
        )
        dispatch_domain_event(
            pres_event,
            entity_id=f"presentation:{pres.id}",
            dedup_key=f"{pres.status}:{pres.presentation_date}:{pres.presentation_time}",
            recipients=[pres.intern],
            title=f"Presentation Schedule Updated: {pres.project.title}",
            message=(
                f"Your presentation for '{pres.project.title}' status is now '{pres.get_status_display()}'. "
                f"Date: {pres.presentation_date} at {pres.presentation_time}. "
                f"Link: {pres.google_meet_link}"
            ),
            link='/intern/presentations',
        )


# --- Intern Module ---

class InternProfileView(APIView):
    permission_classes = [IsIntern]

    def get(self, request):
        intern = request.user
        if not intern.internship_periods.exists():
            allocate_internship_periods_for_intern(intern)
        assignments = ProjectAssignment.objects.filter(intern=intern).select_related('project', 'mentor', 'internship_period')
        presentations = PresentationSchedule.objects.filter(intern=intern).select_related('project', 'mentor')
        certificate = Certificate.objects.filter(intern=intern).order_by('-request_date').first()
        periods = InternshipPeriod.objects.filter(intern=intern).order_by('period_number')
        notes = MentorNote.objects.filter(intern=intern).select_related('mentor').order_by('-note_date', '-created_at')
        extensions = ExtensionRequest.objects.filter(intern=intern).select_related('assignment').order_by('-created_at')

        completed_count = assignments.filter(status=ProjectAssignmentStatus.COMPLETED).count()
        total_assigned = assignments.count()
        avg_score = assignments.filter(score__isnull=False).aggregate(Avg('score'))['score__avg']
        notes_data = MentorNoteSerializer(notes, many=True).data
        periods_list = list(periods)
        completed_periods = [
            p for p in periods_list
            if p.status in ('Completed', 'Certificate Pending', 'Certificate Approved')
        ]
        if periods_list:
            start_dt = periods_list[0].start_date
            end_dt = periods_list[-1].end_date
            latest_completion_dt = max((p.completion_date for p in periods_list if p.completion_date), default=None)
            if len(completed_periods) == len(periods_list):
                if all(p.status == 'Certificate Approved' for p in periods_list):
                    overall_internship_status = 'Certificate Approved'
                elif any(p.status == 'Certificate Rejected' for p in periods_list):
                    overall_internship_status = 'Certificate Rejected'
                elif any(p.status == 'Certificate Pending' for p in periods_list):
                    overall_internship_status = 'Certificate Pending'
                else:
                    overall_internship_status = 'Completed'
            elif any(p.status == 'Ongoing' for p in periods_list) or completed_periods:
                overall_internship_status = 'Ongoing'
            else:
                overall_internship_status = periods_list[0].status
        else:
            start_dt = intern.start_date or intern.joining_date
            end_dt = intern.end_date
            latest_completion_dt = certificate.completion_date if certificate else None
            if certificate:
                overall_internship_status = (
                    'Certificate Approved' if certificate.status == 'APPROVED'
                    else 'Certificate Rejected' if certificate.status == 'REJECTED'
                    else 'Certificate Pending'
                )
            else:
                overall_internship_status = 'Ongoing' if intern.is_active_intern else 'Completed'

        return Response({
            'user': UserSerializer(intern).data,
            'periods': InternshipPeriodSerializer(periods_list, many=True).data,
            'internship_overview': {
                'overall_status': overall_internship_status,
                'start_date': start_dt.isoformat() if start_dt else None,
                'end_date': end_dt.isoformat() if end_dt else None,
                'completion_date': latest_completion_dt.isoformat() if latest_completion_dt else None,
                'completed_periods_count': len(completed_periods),
                'total_periods_count': len(periods_list),
                'distinct_from_project_completion': True,
            },
            'summary': {
                'total_assigned': total_assigned,
                'completed': completed_count,
                'in_progress': assignments.filter(status__in=[ProjectAssignmentStatus.ASSIGNED, ProjectAssignmentStatus.IN_PROGRESS]).count(),
                'submitted': assignments.filter(status__in=[ProjectAssignmentStatus.SUBMITTED, ProjectAssignmentStatus.RESUBMITTED]).count(),
                'average_score': round(float(avg_score), 1) if avg_score else None,
                'completion_percentage': round((completed_count / total_assigned * 100), 1) if total_assigned > 0 else 0
            },
            'assignments': ProjectAssignmentSerializer(assignments, many=True).data,
            'presentations': PresentationScheduleSerializer(presentations, many=True).data,
            'extensions': ExtensionRequestSerializer(extensions, many=True).data,
            'mentor_notes': notes_data,
            'notes': notes_data,
            'certificate': CertificateSerializer(certificate).data if certificate else None
        })


class InternAssignmentsViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsIntern]
    serializer_class = ProjectAssignmentSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        intern = self.request.user
        # Bulk overdue sweep in 1 query (no N+1 per-row save loop)
        today = timezone.localdate(timezone.now())
        ProjectAssignment.objects.filter(
            intern=intern,
            due_date__lt=today,
        ).exclude(
            status__in=[
                ProjectAssignmentStatus.COMPLETED,
                ProjectAssignmentStatus.SUBMITTED,
                ProjectAssignmentStatus.UNDER_REVIEW,
                ProjectAssignmentStatus.RESUBMITTED,
            ]
        ).update(status=ProjectAssignmentStatus.OVERDUE)
        return ProjectAssignment.objects.filter(intern=intern).select_related(
            'project', 'project__created_by', 'intern', 'mentor', 'internship_period'
        ).prefetch_related(
            'project__assignments',
            'submissions__submitted_by',
            'evaluations__evaluated_by',
            'evaluations__submission',
        )

    @action(detail=True, methods=['post'], parser_classes=[MultiPartParser, FormParser, JSONParser])
    def submit(self, request, pk=None):
        assignment = self.get_object()
        if assignment.status == ProjectAssignmentStatus.COMPLETED:
            return Response(
                {'detail': 'This assignment is already completed and cannot accept further submissions.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        file_obj = request.FILES.get('submission_file')
        notes = (request.data.get('submission_notes') or '').strip()
        sub_link = (request.data.get('submission_link') or '').strip()

        if not file_obj and not notes and not sub_link:
            return Response({'detail': 'Please provide submission file, link, or notes.'}, status=status.HTTP_400_BAD_REQUEST)

        # Phase 10 Rule 10: Strict upload validation (extension blocklist + 25 MB cap)
        if file_obj:
            blocked_exts = {'exe', 'bat', 'cmd', 'sh', 'ps1', 'js', 'mjs', 'html', 'htm', 'php', 'dll', 'vbs'}
            ext = file_obj.name.rsplit('.', 1)[-1].lower() if '.' in file_obj.name else ''
            if ext in blocked_exts:
                return Response(
                    {'detail': f'File extension .{ext} is blocked for security reasons.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if getattr(file_obj, 'size', 0) > 25 * 1024 * 1024:
                return Response(
                    {'detail': 'Submission file exceeds the 25 MB maximum upload limit.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        # Rule 2: Append-only Submission history; never overwrite prior Submission rows!
        existing_sub_count = Submission.objects.filter(assignment=assignment).count()
        new_sub = Submission.objects.create(
            assignment=assignment,
            submitted_by=request.user,
            submission_file=file_obj if file_obj else None,
            submission_link=sub_link,
            submission_notes=notes,
        )

        if file_obj:
            assignment.submission_file = new_sub.submission_file
        assignment.submission_notes = notes
        is_resubmission = (
            existing_sub_count > 0
            or assignment.status == ProjectAssignmentStatus.REVISION_REQUIRED
            or assignment.submitted_at is not None
        )
        assignment.submitted_at = new_sub.submitted_at
        assignment.status = ProjectAssignmentStatus.RESUBMITTED if is_resubmission else ProjectAssignmentStatus.SUBMITTED
        assignment.save()

        record_activity_log(
            request.user,
            'PROJECT_RESUBMITTED' if is_resubmission else 'PROJECT_SUBMITTED',
            'Submission',
            new_sub.id,
            {
                'assignment_id': assignment.id,
                'project': assignment.project.title,
                'version': new_sub.version,
                'status': assignment.status,
            },
            request=request
        )

        # Notify Mentor via central domain event (Rule 8)
        dispatch_domain_event(
            DomainEventType.PROJECT_RESUBMITTED if is_resubmission else DomainEventType.PROJECT_SUBMITTED,
            entity_id=f"submission:{new_sub.id}",
            recipients=[assignment.mentor],
            title=f"Project {'Resubmitted' if is_resubmission else 'Submitted'} (v{new_sub.version}) by {assignment.intern.get_full_name() or assignment.intern.username}",
            message=f"Intern submitted v{new_sub.version} for project '{assignment.project.title}' for review.",
            link='/mentor/assignments',
        )

        if hasattr(assignment, '_prefetched_objects_cache'):
            assignment._prefetched_objects_cache.clear()
        return Response(ProjectAssignmentSerializer(assignment).data)


class InternExtensionViewSet(viewsets.ModelViewSet):
    permission_classes = [IsIntern]
    serializer_class = ExtensionRequestSerializer

    def get_queryset(self):
        return ExtensionRequest.objects.filter(intern=self.request.user).select_related('assignment')

    def create(self, request, *args, **kwargs):
        assignment_id = request.data.get('assignment')
        reason = (request.data.get('reason') or '').strip()
        requested_date = request.data.get('requested_date')

        if not reason:
            return Response({'detail': 'A valid reason is required for an extension request.'}, status=status.HTTP_400_BAD_REQUEST)
        if not requested_date:
            return Response({'detail': 'Requested revised due date is required.'}, status=status.HTTP_400_BAD_REQUEST)

        assignment = get_object_or_404(ProjectAssignment, id=assignment_id, intern=request.user)
        parsed_req_date = parse_date(str(requested_date))
        if not parsed_req_date:
            return Response({'detail': 'Invalid requested_date format. Use YYYY-MM-DD.'}, status=status.HTTP_400_BAD_REQUEST)
        today = timezone.localdate(timezone.now())
        if parsed_req_date < today:
            return Response({'detail': 'Requested extension date cannot be in the past.'}, status=status.HTTP_400_BAD_REQUEST)
        if assignment.due_date and parsed_req_date <= assignment.due_date:
            return Response(
                {'detail': f'Requested extension date must be after the current due date ({assignment.due_date}).'},
                status=status.HTTP_400_BAD_REQUEST
            )

        ext = ExtensionRequest.objects.create(
            assignment=assignment,
            intern=request.user,
            reason=reason,
            requested_date=parsed_req_date,
            status=ExtensionRequest.RequestStatus.PENDING
        )

        record_activity_log(
            request.user, 'EXTENSION_REQUESTED', 'ExtensionRequest', ext.id,
            {
                'assignment_id': assignment.id,
                'project': assignment.project.title,
                'requested_date': str(requested_date),
            },
            request=request
        )

        dispatch_domain_event(
            DomainEventType.EXTENSION_REQUESTED,
            entity_id=f"extension:{ext.id}",
            recipients=[assignment.mentor],
            title=f"Extension Requested for {assignment.project.title}",
            message=(
                f"Intern {request.user.get_full_name() or request.user.username} requested a deadline extension "
                f"to {requested_date}. Reason: {reason}"
            ),
            link='/mentor/extensions',
        )

        return Response(ExtensionRequestSerializer(ext).data, status=status.HTTP_201_CREATED)


class InternPresentationsView(APIView):
    permission_classes = [IsIntern]

    def get(self, request):
        presentations = PresentationSchedule.objects.filter(intern=request.user).select_related('project', 'mentor')
        return Response(PresentationScheduleSerializer(presentations, many=True).data)


class InternCertificateView(APIView):
    permission_classes = [IsIntern]

    def get(self, request):
        certs = Certificate.objects.filter(intern=request.user).select_related(
            'internship_period', 'completed_by_mentor', 'approved_by'
        ).order_by('internship_period__period_number', '-request_date')
        return Response(CertificateSerializer(certs, many=True).data)

    def post(self, request):
        """
        Rule 3 & Rule 5: Internship completion is performed exclusively by a Mentor;
        certificate requests are auto-created only after Mentor completion.
        """
        return Response(
            {
                'detail': (
                    'Certificate requests are automatically created only after your Mentor '
                    'marks your internship or internship period as completed.'
                )
            },
            status=status.HTTP_403_FORBIDDEN
        )


# --- Common Notifications Module (Phase 6 Notification Centre & EmailLog Retry) ---

class NotificationViewSet(viewsets.ModelViewSet):
    """
    Phase 6 Notification Centre: strictly per-user scoped, with read/unread filtering,
    type filtering, history search, mark-read, mark-unread, mark-all-read, and unread-count.
    """
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = NotificationSerializer

    def get_queryset(self):
        qs = Notification.objects.filter(recipient=self.request.user).order_by('-created_at')
        is_read_param = (self.request.query_params.get('is_read') or '').strip().lower()
        notif_type = (self.request.query_params.get('type') or self.request.query_params.get('notification_type') or '').strip()
        search_q = (self.request.query_params.get('q') or self.request.query_params.get('search') or '').strip()

        if is_read_param in ('true', '1', 'yes'):
            qs = qs.filter(is_read=True)
        elif is_read_param in ('false', '0', 'no'):
            qs = qs.filter(is_read=False)
        if notif_type and notif_type.upper() != 'ALL':
            qs = qs.filter(notification_type__iexact=notif_type)
        if search_q:
            qs = qs.filter(Q(title__icontains=search_q) | Q(message__icontains=search_q))
        return qs

    @action(detail=False, methods=['get'], url_path='unread-count')
    def unread_count(self, request):
        count = Notification.objects.filter(recipient=request.user, is_read=False).count()
        return Response({'unread_count': count})

    @action(detail=True, methods=['post'], url_path='mark-read')
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        notification.is_read = True
        notification.save(update_fields=['is_read'])
        return Response({'status': 'marked as read', 'id': notification.id, 'is_read': True})

    @action(detail=True, methods=['post'], url_path='mark-unread')
    def mark_unread(self, request, pk=None):
        notification = self.get_object()
        notification.is_read = False
        notification.save(update_fields=['is_read'])
        return Response({'status': 'marked as unread', 'id': notification.id, 'is_read': False})

    @action(detail=False, methods=['post'], url_path='mark-all-read')
    def mark_all_read(self, request):
        updated = Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
        return Response({'status': 'all marked as read', 'updated': updated})


class EmailLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Phase 6 EmailLog governance endpoint for HR and Admin:
    inspect email delivery history (`SENT`, `FAILED`, `LOGGED`) and retry failed deliveries.
    """
    permission_classes = [IsHR]
    serializer_class = EmailLogSerializer

    def get_queryset(self):
        qs = EmailLog.objects.select_related('recipient_user').all().order_by('-sent_at')
        status_filter = (self.request.query_params.get('status') or '').strip().upper()
        search_q = (self.request.query_params.get('q') or '').strip()
        if status_filter and status_filter != 'ALL':
            qs = qs.filter(status=status_filter)
        if search_q:
            qs = qs.filter(
                Q(recipient_email__icontains=search_q)
                | Q(subject__icontains=search_q)
                | Q(event_id__icontains=search_q)
            )
        return qs

    @action(detail=True, methods=['post'], url_path='retry')
    def retry(self, request, pk=None):
        email_log = self.get_object()
        updated = retry_email_log(email_log)
        record_activity_log(
            request.user,
            'EMAIL_LOG_RETRIED',
            'EmailLog',
            updated.id,
            {
                'recipient_email': updated.recipient_email,
                'status': updated.status,
                'retry_count': updated.retry_count,
            },
            request=request,
        )
        return Response(EmailLogSerializer(updated).data)


# --- Automated Deadline Check View (Can be invoked manually or scheduled via Celery Beat) ---

class DeadlineReminderCheckView(APIView):
    permission_classes = [IsHROrMentor]

    def post(self, request):
        from .tasks import send_daily_deadline_reminders
        from .intern_import_service import parse_flexible_date
        raw_ref_date = request.data.get('reference_date')
        tz_name = request.data.get('timezone') or None
        ref_date = parse_flexible_date(raw_ref_date) if raw_ref_date else None
        result = send_daily_deadline_reminders(reference_date=ref_date, tz_name=tz_name)
        return Response({'status': 'ok', 'reminders_sent': result['sent'], **result})


# --- Admin Website Branding & Dynamic Theme Customization Module ---

def get_or_create_branding():
    obj, _ = WebsiteBranding.objects.get_or_create(id=1)
    return obj


def sync_branding_to_site_setting(branding, actor=None):
    """Phase 9: Keeps canonical SiteSetting(key='site_logo') synced with WebsiteBranding."""
    SiteSetting.objects.update_or_create(
        key='site_logo',
        defaults={
            'site_name': branding.site_name,
            'logo': branding.primary_logo,
            'dark_logo': branding.dark_logo,
            'light_logo': branding.light_logo,
            'mobile_logo': branding.mobile_logo,
            'favicon': branding.favicon,
            'updated_by': actor,
        },
    )


def get_or_create_published_theme():
    obj = WebsiteTheme.objects.filter(is_active=True, is_draft=False).first()
    if not obj:
        obj = WebsiteTheme.objects.create(is_active=True, is_draft=False)
    return obj


class PublicWebsiteConfigView(APIView):
    """Public endpoint returning published branding (with /assets/logo.* fallback) and active published theme."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        from .services import resolve_portal_branding
        branding = get_or_create_branding()
        theme = get_or_create_published_theme()
        branding_data = WebsiteBrandingSerializer(branding).data
        resolved = resolve_portal_branding()
        if branding_data.get('primary_logo') in ('', '/beat-logo.png') and not resolved['using_placeholder']:
            branding_data['primary_logo'] = resolved['logo_src']
            branding_data['favicon'] = resolved['logo_src']
        return Response({
            'branding': branding_data,
            'theme': WebsiteThemeSerializer(theme).data,
            'logo_source_meta': {
                'using_placeholder': resolved['using_placeholder'],
                'dropin_path': 'assets/logo.{png,svg,webp,jpg}',
            },
        })


class AdminBrandingView(APIView):
    permission_classes = [IsAdminUserRole]

    def get(self, request):
        return Response(WebsiteBrandingSerializer(get_or_create_branding()).data)

    def put(self, request):
        branding = get_or_create_branding()
        serializer = WebsiteBrandingSerializer(branding, data=request.data, partial=True)
        if serializer.is_valid():
            saved = serializer.save(updated_by=request.user)
            sync_branding_to_site_setting(saved, actor=request.user)
            record_activity_log(
                request.user, 'BRANDING_UPDATED', 'WebsiteBranding', saved.id,
                {'site_name': saved.site_name},
                request=request
            )
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AdminBrandingUploadView(APIView):
    permission_classes = [IsAdminUserRole]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    ALLOWED_EXT = {'png', 'jpg', 'jpeg', 'svg', 'webp', 'ico'}
    MAX_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB

    def post(self, request):
        variant = request.data.get('variant', 'primary_logo')
        valid_variants = {'primary_logo', 'dark_logo', 'light_logo', 'mobile_logo', 'favicon'}
        if variant not in valid_variants:
            return Response({'detail': 'Invalid logo variant.'}, status=status.HTTP_400_BAD_REQUEST)

        file_obj = request.FILES.get('file')
        data_url = request.data.get('data_url') or request.data.get('file_url') or request.data.get('url')

        branding = get_or_create_branding()

        if file_obj:
            ext = file_obj.name.rsplit('.', 1)[-1].lower() if '.' in file_obj.name else ''
            if ext not in self.ALLOWED_EXT:
                return Response(
                    {'error': f'Unsupported file format .{ext}. Allowed: PNG, JPG, JPEG, SVG, WebP.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if file_obj.size > self.MAX_SIZE_BYTES:
                return Response({'error': 'File exceeds 5 MB limit.'}, status=status.HTTP_400_BAD_REQUEST)

            raw_head = file_obj.read(4096)
            file_obj.seek(0)
            if ext == 'svg':
                text_sample = raw_head.decode('utf-8', errors='ignore').lower()
                if '<script' in text_sample or 'onload=' in text_sample or 'javascript:' in text_sample:
                    return Response({'error': 'Unsafe SVG script content rejected.'}, status=status.HTTP_400_BAD_REQUEST)

            from django.core.files.storage import default_storage
            import uuid
            saved_path = default_storage.save(f"branding/{variant}_{uuid.uuid4().hex[:8]}.{ext}", file_obj)
            setattr(branding, variant, f"/media/{saved_path}")
        elif data_url:
            lower_url = str(data_url).lower()
            if '<script' in lower_url or 'javascript:' in lower_url or 'onload=' in lower_url:
                return Response({'error': 'Unsafe SVG rejected.'}, status=status.HTTP_400_BAD_REQUEST)
            if not any(t in lower_url for t in ['image/png', 'image/jpeg', 'image/jpg', 'image/svg', 'image/webp', '.png', '.svg', '.jpg', '.webp']):
                return Response({'error': 'Unsupported image format.'}, status=status.HTTP_400_BAD_REQUEST)
            setattr(branding, variant, data_url)
        else:
            return Response({'error': 'No image file provided.'}, status=status.HTTP_400_BAD_REQUEST)

        if request.data.get('site_name'):
            branding.site_name = request.data.get('site_name')
        branding.updated_by = request.user
        branding.save()
        sync_branding_to_site_setting(branding, actor=request.user)
        record_activity_log(
            request.user, 'BRANDING_LOGO_UPLOADED', 'WebsiteBranding', branding.id,
            {'variant': variant},
            request=request
        )
        serialized = WebsiteBrandingSerializer(branding).data
        return Response({
            'status': 'uploaded',
            'variant': variant,
            'url': getattr(branding, variant),
            'branding': serialized,
            **serialized,
        })


class AdminBrandingLogoDeleteView(APIView):
    permission_classes = [IsAdminUserRole]

    def delete(self, request):
        variant = request.data.get('variant') or request.query_params.get('variant') or 'all'
        branding = get_or_create_branding()
        valid_variants = {'primary_logo', 'dark_logo', 'light_logo', 'mobile_logo', 'favicon'}
        if variant == 'all':
            for v in valid_variants:
                setattr(branding, v, '/beat-logo.png')
            branding.site_name = 'Beat Internship Portal'
        elif variant in valid_variants:
            setattr(branding, variant, '/beat-logo.png')
        else:
            return Response({'error': 'Invalid logo variant.'}, status=status.HTTP_400_BAD_REQUEST)
        branding.updated_by = request.user
        branding.save()
        sync_branding_to_site_setting(branding, actor=request.user)
        record_activity_log(
            request.user, 'BRANDING_LOGO_RESET', 'WebsiteBranding', branding.id,
            {'variant': variant},
            request=request
        )
        serialized = WebsiteBrandingSerializer(branding).data
        return Response({'status': 'reset', 'branding': serialized, **serialized})


class AdminThemeView(APIView):
    permission_classes = [IsAdminUserRole]

    def get(self, request):
        published = get_or_create_published_theme()
        draft = WebsiteTheme.objects.filter(is_draft=True).order_by('-updated_at').first()
        return Response({
            'published': WebsiteThemeSerializer(published).data,
            'draft': WebsiteThemeSerializer(draft).data if draft else None,
        })

    def put(self, request):
        published = get_or_create_published_theme()
        serializer = WebsiteThemeSerializer(published, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save(is_active=True, is_draft=False)
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AdminThemeDraftView(APIView):
    permission_classes = [IsAdminUserRole]

    def post(self, request):
        draft = WebsiteTheme.objects.filter(is_draft=True).order_by('-updated_at').first()
        if not draft:
            draft = WebsiteTheme(is_draft=True, is_active=False)
        serializer = WebsiteThemeSerializer(draft, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save(is_draft=True, is_active=False)
            return Response({'status': 'draft_saved', 'draft': serializer.data, **serializer.data})
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AdminThemePublishView(APIView):
    permission_classes = [IsAdminUserRole]

    def post(self, request):
        published = get_or_create_published_theme()
        payload = request.data
        if not payload:
            draft = WebsiteTheme.objects.filter(is_draft=True).order_by('-updated_at').first()
            if draft:
                payload = WebsiteThemeSerializer(draft).data
        serializer = WebsiteThemeSerializer(published, data=payload, partial=True)
        if serializer.is_valid():
            serializer.save(is_active=True, is_draft=False)
            WebsiteTheme.objects.filter(is_draft=True).delete()
            return Response({'status': 'published', 'theme': serializer.data, **serializer.data})
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AdminThemeResetView(APIView):
    permission_classes = [IsAdminUserRole]

    def post(self, request):
        WebsiteTheme.objects.all().delete()
        published = get_or_create_published_theme()
        serialized = WebsiteThemeSerializer(published).data
        return Response({'status': 'reset', 'theme': serialized, **serialized})


# --- HR Intern Departments, Programs, Bulk CSV/Excel Import & Export ---

class HRDepartmentViewSet(viewsets.ModelViewSet):
    permission_classes = [IsHR]
    serializer_class = InternDepartmentSerializer

    def get_queryset(self):
        ensure_default_departments_and_programs()
        return InternDepartment.objects.all().order_by('name')


class HRProgramViewSet(viewsets.ModelViewSet):
    permission_classes = [IsHR]
    serializer_class = InternshipProgramSerializer

    def get_queryset(self):
        ensure_default_departments_and_programs()
        return InternshipProgram.objects.select_related('department_ref').all().order_by('title')


class HRInternImportPreviewView(APIView):
    permission_classes = [IsHR]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request):
        ensure_default_departments_and_programs()
        file_obj = request.FILES.get('file')
        if file_obj:
            try:
                headers, rows, file_type = parse_uploaded_table_file(file_obj, file_obj.name)
            except ValueError as e:
                return Response({'detail': str(e), 'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
            file_name = file_obj.name
        else:
            rows = request.data.get('rows') or []
            if not isinstance(rows, list) or len(rows) == 0:
                return Response(
                    {'detail': 'Please upload a valid CSV or Excel file or provide rows.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            headers = request.data.get('headers') or list(rows[0].keys())
            file_name = request.data.get('file_name', 'interns_import.csv')
            file_type = request.data.get('file_type', 'CSV')

        detected_mapping = auto_detect_column_mapping(headers)
        validation = validate_import_rows(rows, column_mapping=detected_mapping)

        return Response({
            'file_name': file_name,
            'file_type': file_type,
            'headers': headers,
            'system_fields': SYSTEM_FIELDS,
            'column_mapping': detected_mapping,
            'total_records': len(rows),
            'raw_rows': rows,
            'validation': validation,
        })


class HRInternImportValidateView(APIView):
    permission_classes = [IsHR]

    def post(self, request):
        rows = request.data.get('rows') or []
        column_mapping = request.data.get('column_mapping') or {}
        if not isinstance(rows, list):
            return Response({'detail': 'Invalid rows payload.'}, status=status.HTTP_400_BAD_REQUEST)
        validation = validate_import_rows(rows, column_mapping=column_mapping)
        return Response(validation)


class HRInternImportConfirmView(APIView):
    permission_classes = [IsHR]

    def post(self, request):
        rows = request.data.get('rows') or []
        column_mapping = request.data.get('column_mapping') or None
        file_name = request.data.get('file_name') or 'interns_import.csv'
        file_type = request.data.get('file_type') or 'CSV'
        skip_invalid = bool(request.data.get('skip_invalid', True))
        duplicate_action = request.data.get('duplicate_action') or 'skip'
        confirm_update_existing = bool(request.data.get('confirm_update_existing', False))

        if not isinstance(rows, list) or len(rows) == 0:
            return Response({'detail': 'No records provided to import.'}, status=status.HTTP_400_BAD_REQUEST)

        if duplicate_action == 'update' and not confirm_update_existing:
            return Response(
                {'detail': 'Explicit confirmation (confirm_update_existing=true) is required to update existing intern records.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        result = execute_import_confirm(
            raw_rows=rows,
            column_mapping=column_mapping,
            file_name=file_name,
            file_type=file_type,
            skip_invalid=skip_invalid,
            duplicate_action=duplicate_action,
            confirm_update_existing=confirm_update_existing,
            imported_by=request.user,
        )
        if result.get('status') == 'aborted':
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_200_OK)


class HRInternImportHistoryView(APIView):
    permission_classes = [IsHR]

    def get(self, request):
        histories = ImportHistory.objects.all().order_by('-imported_at')[:100]
        return Response(ImportHistorySerializer(histories, many=True).data)


class HRInternExportView(APIView):
    permission_classes = [IsHR]

    def perform_content_negotiation(self, request, force=False):
        return (self.get_renderers()[0], '*/*')

    def get(self, request):
        ensure_default_departments_and_programs()
        export_format = (request.query_params.get('format') or request.query_params.get('export_format') or 'csv').lower()
        interns = User.objects.filter(role=UserRole.INTERN).select_related(
            'assigned_mentor', 'department_ref', 'hr_contact'
        ).order_by('id')

        dept = (request.query_params.get('department') or '').strip()
        status_param = (request.query_params.get('status') or '').strip()
        if dept:
            interns = interns.filter(Q(department_ref__name__iexact=dept) | Q(department__iexact=dept))
        if status_param:
            interns = interns.filter(intern_status__iexact=status_param)

        headers = [
            'Intern ID', 'Full Name', 'Email', 'Phone', 'Gender',
            'College / University', 'Course / Degree', 'Department',
            'Internship Role', 'Start Date', 'End Date', 'Duration',
            'Assigned Mentor', 'Status', 'Address'
        ]

        rows_data = []
        for idx, i in enumerate(interns, start=1):
            code = i.intern_code or f"INT-{timezone.now().year}-{i.id:04d}"
            full_name = f"{i.first_name} {i.last_name}".strip() or i.username
            dept_name = i.department_ref.name if i.department_ref else (i.department or 'Data Analytics')
            mentor_name = (
                f"{i.assigned_mentor.first_name} {i.assigned_mentor.last_name}".strip() or i.assigned_mentor.username
            ) if i.assigned_mentor else 'Unassigned'

            rows_data.append([
                sanitize_spreadsheet_cell(code),
                sanitize_spreadsheet_cell(full_name),
                sanitize_spreadsheet_cell(i.email),
                sanitize_spreadsheet_cell(i.phone),
                sanitize_spreadsheet_cell(i.gender),
                sanitize_spreadsheet_cell(i.college),
                sanitize_spreadsheet_cell(i.course or i.education_qualification),
                sanitize_spreadsheet_cell(dept_name),
                sanitize_spreadsheet_cell(i.internship_role or 'Data Analytics Intern'),
                sanitize_spreadsheet_cell(i.start_date.isoformat() if i.start_date else ''),
                sanitize_spreadsheet_cell(i.end_date.isoformat() if i.end_date else ''),
                sanitize_spreadsheet_cell(i.internship_duration),
                sanitize_spreadsheet_cell(mentor_name),
                sanitize_spreadsheet_cell(i.intern_status or 'Active'),
                sanitize_spreadsheet_cell(i.address),
            ])

        if export_format in ('xlsx', 'excel'):
            import io as _io
            import openpyxl
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = 'Interns'
            ws.append(headers)
            for row in rows_data:
                ws.append(row)
            buf = _io.BytesIO()
            wb.save(buf)
            buf.seek(0)
            response = HttpResponse(
                buf.getvalue(),
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = 'attachment; filename="interns_export.xlsx"'
            return response

        import csv as _csv
        import io as _io
        str_buf = _io.StringIO()
        writer = _csv.writer(str_buf)
        writer.writerow(headers)
        for row in rows_data:
            writer.writerow(row)
        response = HttpResponse(str_buf.getvalue(), content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="interns_export.csv"'
        return response


# --- Phase 7: Attendance (Configurable Roles, Server-Side Timestamps, Overnight, Reports & Manual Correction) ---

def is_attendance_enabled_for_role(role):
    from django.conf import settings as django_settings
    enabled = getattr(django_settings, 'ATTENDANCE_ENABLED_ROLES', ['HR', 'MENTOR', 'INTERN', 'ADMIN'])
    return str(role or '').upper() in {str(r).upper() for r in enabled}


def allow_multiple_attendance_sessions_per_day():
    from django.conf import settings as django_settings
    return bool(getattr(django_settings, 'ATTENDANCE_ALLOW_MULTIPLE_SESSIONS_PER_DAY', True))


class StaffAttendanceViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = StaffAttendanceSerializer

    def perform_content_negotiation(self, request, force=False):
        if request.path.rstrip('/').endswith('/export'):
            return (self.get_renderers()[0], '*/*')
        return super().perform_content_negotiation(request, force=force)

    def get_queryset(self):
        user = self.request.user
        if user.role in [UserRole.ADMIN, UserRole.HR]:
            qs = StaffAttendance.objects.select_related('user', 'corrected_by').all()
        else:
            qs = StaffAttendance.objects.select_related('user', 'corrected_by').filter(user=user)

        date_param = (self.request.query_params.get('date') or '').strip()
        date_from = (self.request.query_params.get('date_from') or self.request.query_params.get('start_date') or '').strip()
        date_to = (self.request.query_params.get('date_to') or self.request.query_params.get('end_date') or '').strip()
        month_param = (self.request.query_params.get('month') or '').strip()
        user_param = (self.request.query_params.get('user') or self.request.query_params.get('employee') or '').strip()
        role_param = (self.request.query_params.get('role') or '').strip()
        status_param = (self.request.query_params.get('status') or '').strip()
        flagged_param = (self.request.query_params.get('flagged') or '').strip().lower()

        if date_param:
            qs = qs.filter(date=date_param)
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        if month_param and '-' in month_param:
            parts = month_param.split('-')
            if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                qs = qs.filter(date__year=int(parts[0]), date__month=int(parts[1]))
        if user_param:
            if user_param.isdigit():
                qs = qs.filter(user_id=int(user_param))
            else:
                qs = qs.filter(
                    Q(employee_name__icontains=user_param)
                    | Q(employee_code__icontains=user_param)
                    | Q(user__username__icontains=user_param)
                    | Q(user__email__icontains=user_param)
                )
        if role_param and role_param.upper() != 'ALL':
            qs = qs.filter(role__iexact=role_param)
        if status_param and status_param.upper() != 'ALL':
            qs = qs.filter(status__iexact=status_param)
        if flagged_param in ('true', '1', 'yes'):
            qs = qs.filter(is_flagged_missing_punch_out=True)
        elif flagged_param in ('false', '0', 'no'):
            qs = qs.filter(is_flagged_missing_punch_out=False)
        return qs.order_by('-date', '-punch_in_time')

    def create(self, request, *args, **kwargs):
        return Response(
            {'detail': 'Direct record creation is disabled. Use /api/attendance/punch-in/ for server-timestamped attendance.'},
            status=status.HTTP_405_METHOD_NOT_ALLOWED
        )

    def update(self, request, *args, **kwargs):
        return Response(
            {'detail': 'Use POST /api/attendance/<id>/correct/ with a mandatory reason for manual corrections.'},
            status=status.HTTP_405_METHOD_NOT_ALLOWED
        )

    def partial_update(self, request, *args, **kwargs):
        return self.update(request, *args, **kwargs)

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        now = timezone.now()
        today = timezone.localdate(now) if timezone.is_aware(now) else now.date()
        present_today = queryset.filter(date=today).values('user_id').distinct().count()
        total_hours = round(sum(float(r.total_working_hours or 0) for r in queryset), 2)
        return Response({
            'records': serializer.data,
            'results': serializer.data,
            'summary': {
                'total_records': len(serializer.data),
                'present_today': present_today,
                'total_hours': total_hours,
                'flagged_count': queryset.filter(is_flagged_missing_punch_out=True).count(),
            },
        })

    @action(detail=False, methods=['post'], url_path='punch-in')
    def punch_in(self, request):
        user = request.user
        if not is_attendance_enabled_for_role(user.role):
            return Response(
                {'detail': f'Attendance tracking is currently disabled for role {user.role}.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Server-side timestamps ONLY (any client-supplied timestamp is ignored)
        now = timezone.now()
        today = timezone.localdate(now) if timezone.is_aware(now) else now.date()

        # Always enforce strictly ONE open session at a time
        active_session = StaffAttendance.objects.filter(
            user=user,
            punch_out_time__isnull=True
        ).first()
        if active_session:
            return Response(
                {'detail': 'You already have an active punch-in session. Please punch out first.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not allow_multiple_attendance_sessions_per_day():
            existing_today = StaffAttendance.objects.filter(user=user, date=today).first()
            if existing_today:
                return Response(
                    {'detail': 'Multiple sessions per day are disabled. You have already completed today\'s session.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        notes = (request.data.get('notes') or '').strip()
        record = StaffAttendance.objects.create(
            user=user,
            role=user.role,
            date=today,
            punch_in_time=now,
            status=StaffAttendance.AttendanceStatus.PRESENT,
            notes=notes,
        )
        record_activity_log(
            user, 'ATTENDANCE_PUNCH_IN', 'StaffAttendance', record.id,
            {'date': str(today), 'punch_in_time': now.isoformat(), 'role': user.role},
            request=request
        )
        return Response(StaffAttendanceSerializer(record).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], url_path='punch-out')
    def punch_out(self, request):
        user = request.user
        if not is_attendance_enabled_for_role(user.role):
            return Response(
                {'detail': f'Attendance tracking is currently disabled for role {user.role}.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Server-side timestamps ONLY
        now = timezone.now()

        active_session = StaffAttendance.objects.filter(
            user=user,
            punch_out_time__isnull=True
        ).order_by('-punch_in_time').first()

        if not active_session:
            return Response(
                {'detail': 'Cannot punch out without an active punch-in session.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        active_session.punch_out_time = now
        active_session.is_flagged_missing_punch_out = False
        if active_session.status == StaffAttendance.AttendanceStatus.MISSED_PUNCH_OUT:
            active_session.status = StaffAttendance.AttendanceStatus.PRESENT
        if request.data.get('notes'):
            active_session.notes = (request.data.get('notes') or '').strip()
        active_session.save()

        record_activity_log(
            user, 'ATTENDANCE_PUNCH_OUT', 'StaffAttendance', active_session.id,
            {
                'date': str(active_session.date),
                'punch_out_time': now.isoformat(),
                'total_working_hours': float(active_session.total_working_hours),
            },
            request=request
        )
        return Response(StaffAttendanceSerializer(active_session).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='today')
    def today_status(self, request):
        from django.conf import settings as django_settings
        user = request.user
        now = timezone.now()
        today = timezone.localdate(now) if timezone.is_aware(now) else now.date()

        active_session = StaffAttendance.objects.filter(
            user=user,
            punch_out_time__isnull=True
        ).order_by('-punch_in_time').first()
        today_sessions = StaffAttendance.objects.filter(user=user, date=today).order_by('-punch_in_time')
        today_record = today_sessions.first()
        my_records = StaffAttendance.objects.filter(user=user)
        total_hours = sum(float(r.total_working_hours or 0) for r in my_records)
        today_total_hours = sum(float(r.total_working_hours or 0) for r in today_sessions)
        distinct_days = my_records.values('date').distinct().count()

        payload = {
            'server_time': now.isoformat(),
            'today_date': today.isoformat(),
            'attendance_enabled_for_role': is_attendance_enabled_for_role(user.role),
            'enabled_roles': getattr(django_settings, 'ATTENDANCE_ENABLED_ROLES', ['HR', 'MENTOR', 'INTERN', 'ADMIN']),
            'allow_multiple_sessions_per_day': allow_multiple_attendance_sessions_per_day(),
            'is_punched_in': active_session is not None,
            'has_completed_today': bool(today_record and today_record.punch_out_time is not None and not active_session),
            'active_session': StaffAttendanceSerializer(active_session).data if active_session else None,
            'today_record': StaffAttendanceSerializer(today_record).data if today_record else None,
            'today_sessions': StaffAttendanceSerializer(today_sessions, many=True).data,
            'today_total_hours': round(today_total_hours, 2),
            'my_total_hours': round(total_hours, 2),
            'my_days_present': distinct_days,
        }

        if user.role in [UserRole.ADMIN, UserRole.HR]:
            today_all = StaffAttendance.objects.filter(date=today).select_related('user')
            punched_in_ids = set(today_all.values_list('user_id', flat=True))
            active_unpunched_out = StaffAttendance.objects.filter(punch_out_time__isnull=True).select_related('user')
            flagged_count = StaffAttendance.objects.filter(is_flagged_missing_punch_out=True).count()
            enabled_roles = getattr(django_settings, 'ATTENDANCE_ENABLED_ROLES', ['HR', 'MENTOR', 'INTERN', 'ADMIN'])
            all_staff = User.objects.filter(is_active=True, role__in=enabled_roles).exclude(
                intern_status__in=['Inactive', 'Terminated']
            )
            not_punched_in = [
                {
                    'id': u.id,
                    'name': f"{u.first_name} {u.last_name}".strip() or u.username,
                    'role': u.role,
                    'email': u.email,
                }
                for u in all_staff if u.id not in punched_in_ids
            ]
            not_punched_out = [
                {
                    'id': r.user_id,
                    'record_id': r.id,
                    'name': r.employee_name,
                    'role': r.role,
                    'punch_in_time': r.punch_in_time.isoformat(),
                    'is_flagged': r.is_flagged_missing_punch_out,
                }
                for r in active_unpunched_out
            ]
            payload['admin_summary'] = {
                'total_present_today': len(punched_in_ids),
                'currently_punched_in': active_unpunched_out.count(),
                'completed_shift_today': today_all.filter(punch_out_time__isnull=False).values('user_id').distinct().count(),
                'not_punched_in_count': len(not_punched_in),
                'flagged_missing_punch_out_count': flagged_count,
                'not_punched_in_staff': not_punched_in[:50],
                'not_punched_out_staff': not_punched_out[:50],
            }

        return Response(payload)

    @action(detail=False, methods=['get'], url_path='report', permission_classes=[IsHR])
    def report(self, request):
        """
        Phase 7 HR/Admin Attendance Report:
        Filters by role, user/employee, date_from..date_to, date, month, status, flagged.
        Returns daily summaries (summing multi-session & overnight hours) and monthly summaries.
        """
        qs = list(self.get_queryset())
        daily_map = {}
        monthly_map = {}

        for r in qs:
            d_key = (r.date.isoformat(), r.user_id)
            if d_key not in daily_map:
                daily_map[d_key] = {
                    'date': r.date.isoformat(),
                    'user_id': r.user_id,
                    'employee_name': r.employee_name,
                    'employee_code': r.employee_code,
                    'role': r.role,
                    'sessions_count': 0,
                    'total_hours': 0.0,
                    'flagged_count': 0,
                    'corrected_count': 0,
                }
            daily_map[d_key]['sessions_count'] += 1
            daily_map[d_key]['total_hours'] = round(
                daily_map[d_key]['total_hours'] + float(r.total_working_hours or 0), 2
            )
            if r.is_flagged_missing_punch_out:
                daily_map[d_key]['flagged_count'] += 1
            if r.is_manually_corrected:
                daily_map[d_key]['corrected_count'] += 1

            m_str = r.date.strftime('%Y-%m')
            m_key = (m_str, r.user_id)
            if m_key not in monthly_map:
                monthly_map[m_key] = {
                    'month': m_str,
                    'user_id': r.user_id,
                    'employee_name': r.employee_name,
                    'employee_code': r.employee_code,
                    'role': r.role,
                    'days_set': set(),
                    'sessions_count': 0,
                    'total_hours': 0.0,
                    'flagged_count': 0,
                    'corrected_count': 0,
                }
            monthly_map[m_key]['days_set'].add(r.date.isoformat())
            monthly_map[m_key]['sessions_count'] += 1
            monthly_map[m_key]['total_hours'] = round(
                monthly_map[m_key]['total_hours'] + float(r.total_working_hours or 0), 2
            )
            if r.is_flagged_missing_punch_out:
                monthly_map[m_key]['flagged_count'] += 1
            if r.is_manually_corrected:
                monthly_map[m_key]['corrected_count'] += 1

        daily_summary = sorted(daily_map.values(), key=lambda x: (x['date'], x['employee_name']), reverse=True)
        monthly_summary = []
        for entry in sorted(monthly_map.values(), key=lambda x: (x['month'], x['employee_name']), reverse=True):
            days_count = len(entry.pop('days_set'))
            entry['days_present'] = days_count
            monthly_summary.append(entry)

        grand_total_hours = round(sum(float(r.total_working_hours or 0) for r in qs), 2)
        return Response({
            'totals': {
                'total_sessions': len(qs),
                'unique_users': len({r.user_id for r in qs}),
                'total_hours': grand_total_hours,
                'flagged_sessions': sum(1 for r in qs if r.is_flagged_missing_punch_out),
                'corrected_sessions': sum(1 for r in qs if r.is_manually_corrected),
            },
            'daily_summary': daily_summary,
            'monthly_summary': monthly_summary,
            'records': StaffAttendanceSerializer(qs, many=True).data,
        })

    @action(detail=True, methods=['post'], url_path='correct', permission_classes=[IsHR])
    def correct(self, request, pk=None):
        """
        Phase 7 HR/Admin Manual Attendance Correction with mandatory reason & ActivityLog audit.
        """
        from django.utils.dateparse import parse_datetime
        record = self.get_object()
        reason = (request.data.get('reason') or request.data.get('correction_reason') or '').strip()
        if not reason:
            return Response(
                {'detail': 'A mandatory correction reason is required for audit compliance.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        before_snapshot = {
            'punch_in_time': record.punch_in_time.isoformat() if record.punch_in_time else None,
            'punch_out_time': record.punch_out_time.isoformat() if record.punch_out_time else None,
            'status': record.status,
            'total_working_hours': float(record.total_working_hours),
        }

        new_in_raw = request.data.get('punch_in_time')
        new_out_raw = request.data.get('punch_out_time')
        new_status = (request.data.get('status') or '').strip()
        new_notes = request.data.get('notes')

        if new_in_raw:
            parsed_in = parse_datetime(str(new_in_raw))
            if not parsed_in:
                return Response({'detail': 'Invalid ISO punch_in_time format.'}, status=status.HTTP_400_BAD_REQUEST)
            if timezone.is_naive(parsed_in):
                parsed_in = timezone.make_aware(parsed_in, timezone.get_current_timezone())
            record.punch_in_time = parsed_in
            record.date = timezone.localdate(parsed_in)

        if new_out_raw is not None and new_out_raw != '':
            parsed_out = parse_datetime(str(new_out_raw))
            if not parsed_out:
                return Response({'detail': 'Invalid ISO punch_out_time format.'}, status=status.HTTP_400_BAD_REQUEST)
            if timezone.is_naive(parsed_out):
                parsed_out = timezone.make_aware(parsed_out, timezone.get_current_timezone())
            record.punch_out_time = parsed_out
            record.is_flagged_missing_punch_out = False
            record.auto_closed = False

        if record.punch_out_time and record.punch_out_time < record.punch_in_time:
            return Response(
                {'detail': 'Punch-out time cannot be earlier than punch-in time.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if new_status:
            valid_statuses = {c[0].lower(): c[0] for c in StaffAttendance.AttendanceStatus.choices}
            if new_status.lower() not in valid_statuses:
                return Response({'detail': f"Invalid status '{new_status}'."}, status=status.HTTP_400_BAD_REQUEST)
            record.status = valid_statuses[new_status.lower()]
        elif record.punch_out_time and record.status == StaffAttendance.AttendanceStatus.MISSED_PUNCH_OUT:
            record.status = StaffAttendance.AttendanceStatus.PRESENT

        if new_notes is not None:
            record.notes = str(new_notes).strip()

        record.is_manually_corrected = True
        record.correction_reason = reason
        record.corrected_by = request.user
        record.corrected_at = timezone.now()
        record.save()

        record_activity_log(
            request.user,
            'ATTENDANCE_MANUAL_CORRECTION',
            'StaffAttendance',
            record.id,
            {
                'target_user': record.user.username,
                'reason': reason,
                'before': before_snapshot,
                'after': {
                    'punch_in_time': record.punch_in_time.isoformat() if record.punch_in_time else None,
                    'punch_out_time': record.punch_out_time.isoformat() if record.punch_out_time else None,
                    'status': record.status,
                    'total_working_hours': float(record.total_working_hours),
                },
            },
            request=request,
        )
        return Response(StaffAttendanceSerializer(record).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], url_path='check-forgotten', permission_classes=[IsHR])
    def check_forgotten(self, request):
        from .tasks import flag_or_autoclose_forgotten_attendance_sessions
        max_hours = request.data.get('max_open_hours')
        auto_close = request.data.get('auto_close')
        result = flag_or_autoclose_forgotten_attendance_sessions(
            max_open_hours=max_hours,
            auto_close=auto_close,
        )
        return Response(result)

    @action(detail=False, methods=['get'], url_path='export', permission_classes=[IsHR])
    def export_attendance(self, request):
        export_format = (request.query_params.get('format') or request.query_params.get('export_format') or 'csv').lower()
        qs = self.get_queryset()
        headers = [
            'Employee ID', 'Employee Name', 'Role', 'Date',
            'Punch-In Time', 'Punch-Out Time', 'Total Working Hours',
            'Status', 'Flagged Missing Punch-Out', 'Manually Corrected', 'Correction Reason'
        ]
        rows_data = []
        for r in qs:
            rows_data.append([
                sanitize_spreadsheet_cell(r.employee_code),
                sanitize_spreadsheet_cell(r.employee_name),
                sanitize_spreadsheet_cell(r.role),
                sanitize_spreadsheet_cell(r.date.isoformat() if r.date else ''),
                sanitize_spreadsheet_cell(r.punch_in_time.strftime('%Y-%m-%d %H:%M:%S') if r.punch_in_time else ''),
                sanitize_spreadsheet_cell(r.punch_out_time.strftime('%Y-%m-%d %H:%M:%S') if r.punch_out_time else 'Active'),
                sanitize_spreadsheet_cell(f"{r.total_working_hours} hrs ({r.working_hours_display})"),
                sanitize_spreadsheet_cell(r.status),
                sanitize_spreadsheet_cell('Yes' if r.is_flagged_missing_punch_out else 'No'),
                sanitize_spreadsheet_cell('Yes' if r.is_manually_corrected else 'No'),
                sanitize_spreadsheet_cell(r.correction_reason or ''),
            ])

        if export_format in ('xlsx', 'excel'):
            import io as _io
            import openpyxl
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = 'Attendance'
            ws.append(headers)
            for row in rows_data:
                ws.append(row)
            buf = _io.BytesIO()
            wb.save(buf)
            buf.seek(0)
            response = HttpResponse(
                buf.getvalue(),
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = 'attachment; filename="staff_attendance_report.xlsx"'
            return response

        import csv as _csv
        import io as _io
        str_buf = _io.StringIO()
        writer = _csv.writer(str_buf)
        writer.writerow(headers)
        for row in rows_data:
            writer.writerow(row)
        response = HttpResponse(str_buf.getvalue(), content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="staff_attendance_report.csv"'
        return response


# --- Phase 4: Internship Structure Management ---

class InternshipStructureViewSet(viewsets.ModelViewSet):
    """
    Phase 8 Internship Structure CRUD Permissions:
    - Admin: full CRUD (list, retrieve, create, update, partial_update, destroy)
    - HR Manager: view & edit (list, retrieve, update, partial_update); create/delete blocked (403)
    - Mentor / Intern: read-only (list, retrieve)
    """
    serializer_class = InternshipStructureSerializer

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [permissions.IsAuthenticated()]
        if self.action in ['update', 'partial_update']:
            return [IsHR()]
        return [IsAdminUserRole()]

    def get_queryset(self):
        ensure_default_departments_and_programs()
        qs = InternshipStructure.objects.all().order_by('department', 'source')
        dept = (self.request.query_params.get('department') or '').strip()
        search = (self.request.query_params.get('search') or '').strip()
        if dept and dept.upper() != 'ALL':
            qs = qs.filter(department__iexact=dept)
        if search:
            qs = qs.filter(
                Q(department__icontains=search)
                | Q(source__icontains=search)
                | Q(description__icontains=search)
            )
        return qs

    def perform_create(self, serializer):
        obj = serializer.save()
        record_activity_log(
            self.request.user, 'INTERNSHIP_STRUCTURE_CREATED', 'InternshipStructure', obj.id,
            {
                'department': obj.department,
                'source': obj.source,
                'total_duration_months': obj.total_duration_months,
                'number_of_projects': obj.number_of_projects,
            },
            request=self.request
        )

    def perform_update(self, serializer):
        obj = serializer.save()
        record_activity_log(
            self.request.user, 'INTERNSHIP_STRUCTURE_UPDATED', 'InternshipStructure', obj.id,
            {
                'department': obj.department,
                'source': obj.source,
                'total_duration_months': obj.total_duration_months,
                'number_of_projects': obj.number_of_projects,
            },
            request=self.request
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        active_refs = InternshipPeriod.objects.filter(
            structure=instance
        ).exclude(status='Completed').exists()
        if active_refs:
            return Response(
                {'detail': 'Cannot delete this internship structure while it is referenced by active internship periods.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        record_activity_log(
            request.user, 'INTERNSHIP_STRUCTURE_DELETED', 'InternshipStructure', instance.id,
            {'department': instance.department, 'source': instance.source},
            request=request
        )
        return super().destroy(request, *args, **kwargs)


# --- Phase 7: Automated Internship Period Allocation & Management ---

class InternshipPeriodViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = InternshipPeriodSerializer

    def get_queryset(self):
        ensure_default_departments_and_programs()
        user = self.request.user
        # Ensure all existing interns have their periods allocated
        for intern_obj in User.objects.filter(role=UserRole.INTERN):
            if not intern_obj.internship_periods.exists():
                allocate_internship_periods_for_intern(intern_obj)

        qs = InternshipPeriod.objects.select_related(
            'intern', 'assigned_project', 'assigned_mentor', 'structure', 'override_by'
        ).all()

        if user.role == UserRole.INTERN:
            qs = qs.filter(intern=user)
        elif user.role == UserRole.MENTOR:
            qs = qs.filter(Q(assigned_mentor=user) | Q(intern__assigned_mentor=user))

        intern_param = (self.request.query_params.get('intern') or '').strip()
        dept_param = (self.request.query_params.get('department') or '').strip()
        source_param = (self.request.query_params.get('source') or '').strip()
        status_param = (self.request.query_params.get('status') or '').strip()

        if intern_param and intern_param.isdigit():
            qs = qs.filter(intern_id=int(intern_param))
        if dept_param and dept_param.upper() != 'ALL':
            qs = qs.filter(department__iexact=dept_param)
        if source_param and source_param.upper() != 'ALL':
            qs = qs.filter(source__iexact=source_param)
        if status_param and status_param.upper() != 'ALL':
            qs = qs.filter(status__iexact=status_param)

        return qs.order_by('intern_id', 'period_number')

    def update(self, request, *args, **kwargs):
        period = self.get_object()
        user = request.user

        if user.role == UserRole.INTERN:
            return Response(
                {'detail': 'Interns cannot directly modify period allocation records.'},
                status=status.HTTP_403_FORBIDDEN
            )

        next_status = (request.data.get('status') or period.status).strip()
        admin_override = bool(request.data.get('admin_override', False))
        override_reason = (request.data.get('override_reason') or '').strip()

        # Sequential Period Progression Guard (Phase 7.5):
        # An intern cannot move to Period k > 1 (Ongoing, Under Review, Completed) until Period k-1 is Completed
        if period.period_number > 1 and next_status in ['Ongoing', 'Under Review', 'Completed', 'Certificate Pending', 'Certificate Approved'] and next_status != period.status:
            prev_period = InternshipPeriod.objects.filter(
                intern=period.intern,
                period_number=period.period_number - 1
            ).first()
            completed_like = {'Completed', 'Certificate Pending', 'Certificate Approved'}
            if prev_period and prev_period.status not in completed_like:
                if not (user.role in [UserRole.ADMIN, UserRole.HR] and admin_override):
                    return Response(
                        {
                            'detail': (
                                f"Sequential Period Guard: {prev_period.period_title} must be Completed "
                                f"before advancing {period.period_title} to '{next_status}'. "
                                f"HR/Admin may authorize an override with a reason."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )
                period.override_by = user
                period.override_reason = override_reason or 'Authorized HR/Admin sequential override'
                period.save(update_fields=['override_by', 'override_reason'])

        partial = kwargs.pop('partial', True)
        serializer = self.get_serializer(period, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        saved_period = serializer.save()

        if saved_period.status == 'Completed':
            updates = []
            if not saved_period.completion_date:
                saved_period.completion_date = timezone.now().date()
                updates.append('completion_date')
            if saved_period.progress_percentage < 100:
                saved_period.progress_percentage = 100
                updates.append('progress_percentage')
            if updates:
                saved_period.save(update_fields=updates)

        return Response(InternshipPeriodSerializer(saved_period).data)

    @action(detail=False, methods=['post'], url_path='allocate', permission_classes=[IsHR])
    def allocate_for_intern(self, request):
        intern_id = request.data.get('intern_id') or request.data.get('intern')
        regenerate = bool(request.data.get('regenerate', False))
        intern = get_object_or_404(User, id=intern_id, role=UserRole.INTERN)

        if request.data.get('department'):
            intern.department = request.data.get('department')
        if request.data.get('source'):
            intern.source = request.data.get('source')
        if request.data.get('start_date'):
            from .intern_import_service import parse_flexible_date
            intern.start_date = parse_flexible_date(request.data.get('start_date'))
            intern.joining_date = intern.start_date
        intern.save()

        try:
            periods = allocate_internship_periods_for_intern(intern, regenerate=regenerate)
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({
            'intern_id': intern.id,
            'intern_name': f"{intern.first_name} {intern.last_name}".strip() or intern.username,
            'department': intern.department,
            'source': intern.source,
            'total_duration': intern.duration,
            'periods_count': len(periods),
            'periods': InternshipPeriodSerializer(periods, many=True).data,
        })

    @action(detail=True, methods=['post'], url_path='complete', permission_classes=[IsMentor])
    def complete_period(self, request, pk=None):
        """
        Phase 5: Mentor explicitly marks a specific 1-month InternshipPeriod completed
        and auto-creates its CertificateRequest for HR approval.
        """
        period = self.get_object()
        intern = period.intern
        allowed_mentor_ids = get_authorized_owner_mentor_ids(request.user)
        if request.user.role != UserRole.ADMIN and intern.assigned_mentor_id not in allowed_mentor_ids and period.assigned_mentor_id not in allowed_mentor_ids:
            return Response({'detail': 'Access denied.'}, status=status.HTTP_403_FORBIDDEN)
        return complete_internship_or_period_for_mentor(request, intern, period=period)


# --- Phase 1: Admin Governance Module (ADM-01 .. ADM-05) ---

class AdminDashboardView(APIView):
    permission_classes = [IsAdminUserRole]

    def get(self, request):
        total_hr = User.objects.filter(role=UserRole.HR).count()
        total_mentors = User.objects.filter(role=UserRole.MENTOR).count()
        total_interns = User.objects.filter(role=UserRole.INTERN).count()
        active_internships = User.objects.filter(role=UserRole.INTERN, is_active_intern=True).count()
        completed_internships = (
            Internship.objects.filter(status__in=['COMPLETED', 'CERTIFICATE_PENDING', 'CERTIFICATE_APPROVED']).count()
            or Certificate.objects.filter(status='APPROVED').count()
        )
        total_projects = Project.objects.count()
        total_assignments = ProjectAssignment.objects.count()
        completed_assignments = ProjectAssignment.objects.filter(status=ProjectAssignmentStatus.COMPLETED).count()
        pending_assignments = ProjectAssignment.objects.exclude(
            status__in=[ProjectAssignmentStatus.COMPLETED, ProjectAssignmentStatus.OVERDUE]
        ).count()
        overdue_assignments = ProjectAssignment.objects.filter(status=ProjectAssignmentStatus.OVERDUE).count()
        pending_certificates = Certificate.objects.filter(status='PENDING').count()
        approved_certificates = Certificate.objects.filter(status='APPROVED').count()
        avg_score_val = ProjectAssignment.objects.filter(score__isnull=False).aggregate(avg=Avg('score'))['avg']

        breakdowns = _build_org_dashboard_breakdowns()

        return Response({
            'kpis': {
                'total_hr': total_hr,
                'total_mentors': total_mentors,
                'total_interns': total_interns,
                'active_internships': active_internships,
                'completed_internships': completed_internships,
                'total_projects': total_projects,
                'total_assignments': total_assignments,
                'completed_assignments': completed_assignments,
                'pending_assignments': pending_assignments,
                'overdue_assignments': overdue_assignments,
                'pending_certificates': pending_certificates,
                'approved_certificates': approved_certificates,
                'avg_score': round(float(avg_score_val or 0), 1),
            },
            **breakdowns,
        })


class AdminStaffView(APIView):
    permission_classes = [IsAdminUserRole]

    def get(self, request):
        staff = User.objects.filter(role__in=[UserRole.HR, UserRole.MENTOR]).order_by('-id')
        return Response(UserSerializer(staff, many=True).data)

    def post(self, request):
        import secrets
        role = (request.data.get('role') or UserRole.MENTOR).upper()
        if role not in [UserRole.HR, UserRole.MENTOR]:
            return Response(
                {'detail': 'Admin can only create HR Manager or Mentor accounts here.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        name = (request.data.get('name') or request.data.get('full_name') or '').strip()
        email = (request.data.get('email') or '').strip().lower()
        username = (request.data.get('username') or email).strip()
        phone = (request.data.get('phone') or '').strip()

        if not email:
            return Response({'detail': 'Email address is required.'}, status=status.HTTP_400_BAD_REQUEST)
        if User.objects.filter(Q(username__iexact=username) | Q(email__iexact=email)).exists():
            return Response({'detail': 'A staff account with this email or username already exists.'}, status=status.HTTP_400_BAD_REQUEST)

        parts = name.split(' ', 1) if name else [username, '']
        temp_password = request.data.get('password') or f"Beat#{secrets.token_hex(3)}A1"

        staff_user = User(
            username=username,
            email=email,
            first_name=parts[0],
            last_name=parts[1] if len(parts) > 1 else '',
            role=role,
            phone=phone,
            must_change_password=True,
            is_active=True,
        )
        staff_user.set_password(temp_password)
        staff_user.save()

        record_activity_log(
            request.user, 'USER_CREATED', f"User ({role})", staff_user.id,
            {'email': email, 'role': role},
            request=request
        )

        data = UserSerializer(staff_user).data
        data['temp_password'] = temp_password
        return Response(data, status=status.HTTP_201_CREATED)

    def patch(self, request):
        staff_id = request.data.get('id')
        target = get_object_or_404(User, id=staff_id, role__in=[UserRole.HR, UserRole.MENTOR])
        if 'is_active' in request.data:
            target.is_active = bool(request.data.get('is_active'))
        if 'name' in request.data or 'full_name' in request.data:
            raw_name = (request.data.get('name') or request.data.get('full_name') or '').strip()
            if raw_name:
                parts = raw_name.split(' ', 1)
                target.first_name = parts[0]
                target.last_name = parts[1] if len(parts) > 1 else ''
        if 'phone' in request.data:
            target.phone = request.data.get('phone') or ''
        target.save()

        record_activity_log(
            request.user, 'STAFF_ACCOUNT_UPDATED', f"User ({target.role})", target.id,
            {'username': target.username, 'is_active': target.is_active},
            request=request
        )
        return Response(UserSerializer(target).data)


class AdminGrantsView(APIView):
    permission_classes = [IsAdminUserRole]

    def get(self, request):
        grants = MentorAssignment.objects.filter(
            is_cross_mentor_grant=True, active=True
        ).select_related('owner_mentor', 'mentor').order_by('-assigned_at')
        result = [
            {
                'id': g.id,
                'owner_id': g.owner_mentor_id,
                'owner_name': (
                    f"{g.owner_mentor.get_full_name() or g.owner_mentor.username} ({g.owner_mentor.email})"
                    if g.owner_mentor else g.notes.split(' -> ')[0]
                ),
                'grantee_id': g.mentor_id,
                'grantee_name': f"{g.mentor.get_full_name() or g.mentor.username} ({g.mentor.email})",
                'created_at': g.assigned_at.isoformat(),
            }
            for g in grants
        ]
        return Response(result)

    def post(self, request):
        owner_id = request.data.get('owner_id')
        grantee_id = request.data.get('grantee_id')
        owner_name = (request.data.get('owner_name') or '').strip()
        grantee_name = (request.data.get('grantee_name') or '').strip()

        owner_user = User.objects.filter(id=owner_id, role=UserRole.MENTOR).first() if owner_id else None
        grantee_user = User.objects.filter(id=grantee_id, role=UserRole.MENTOR).first() if grantee_id else None
        if not grantee_user:
            grantee_user = User.objects.filter(role=UserRole.MENTOR).first()
        if not owner_user:
            owner_user = User.objects.filter(role=UserRole.MENTOR).exclude(id=getattr(grantee_user, 'id', None)).first() or grantee_user

        grant = MentorAssignment.objects.create(
            mentor=grantee_user,
            owner_mentor=owner_user,
            assigned_by=request.user,
            is_primary=False,
            is_cross_mentor_grant=True,
            active=True,
            notes=f"{owner_name or owner_user.username} -> {grantee_name or grantee_user.username}",
        )
        record_activity_log(
            request.user, 'CROSS_MENTOR_GRANT_CREATED', 'MentorAssignment', grant.id,
            {'owner': owner_name or owner_user.username, 'grantee': grantee_name or grantee_user.username},
            request=request
        )
        return Response({
            'id': grant.id,
            'owner_id': grant.owner_mentor_id,
            'owner_name': owner_name or f"{owner_user.get_full_name() or owner_user.username} ({owner_user.email})",
            'grantee_id': grant.mentor_id,
            'grantee_name': grantee_name or f"{grantee_user.get_full_name() or grantee_user.username} ({grantee_user.email})",
            'created_at': grant.assigned_at.isoformat(),
        }, status=status.HTTP_201_CREATED)

    def delete(self, request):
        grant_id = request.data.get('id') or request.query_params.get('id')
        grant = get_object_or_404(MentorAssignment, id=grant_id, is_cross_mentor_grant=True)
        grant.active = False
        grant.revoked_at = timezone.now()
        grant.save(update_fields=['active', 'revoked_at'])
        record_activity_log(
            request.user, 'CROSS_MENTOR_GRANT_REVOKED', 'MentorAssignment', grant.id,
            {'grant_id': grant.id},
            request=request
        )
        return Response({'status': 'revoked'})


class AdminCertificateTemplateView(APIView):
    permission_classes = [IsAdminUserRole]

    def _get_template(self):
        tpl, _ = CertificateTemplate.objects.get_or_create(
            id=1,
            defaults={
                'organisation': 'Beat Education',
                'program_title': 'Data Analytics Internship Program',
                'body_text': 'has successfully completed the internship program',
                'signatory_name': 'Authorised Signatory',
                'signatory_title': 'Program Director',
                'accent_color': '#4C3D9F',
            }
        )
        return tpl

    def _serialize(self, tpl):
        return {
            'id': tpl.id,
            'organisation': tpl.organisation,
            'programTitle': tpl.program_title,
            'program_title': tpl.program_title,
            'bodyText': tpl.body_text,
            'body_text': tpl.body_text,
            'signatoryName': tpl.signatory_name,
            'signatory_name': tpl.signatory_name,
            'signatoryTitle': tpl.signatory_title,
            'signatory_title': tpl.signatory_title,
            'accentColor': tpl.accent_color,
            'accent_color': tpl.accent_color,
            'updated_at': tpl.updated_at.isoformat() if tpl.updated_at else None,
        }

    def get(self, request):
        return Response(self._serialize(self._get_template()))

    def put(self, request):
        tpl = self._get_template()
        tpl.organisation = request.data.get('organisation', tpl.organisation)
        tpl.program_title = request.data.get('programTitle') or request.data.get('program_title') or tpl.program_title
        tpl.body_text = request.data.get('bodyText') or request.data.get('body_text') or tpl.body_text
        tpl.signatory_name = request.data.get('signatoryName') or request.data.get('signatory_name') or tpl.signatory_name
        tpl.signatory_title = request.data.get('signatoryTitle') or request.data.get('signatory_title') or tpl.signatory_title
        tpl.accent_color = request.data.get('accentColor') or request.data.get('accent_color') or tpl.accent_color
        tpl.updated_by = request.user
        tpl.save()
        record_activity_log(
            request.user, 'CERTIFICATE_TEMPLATE_UPDATED', 'CertificateTemplate', tpl.id,
            {'organisation': tpl.organisation, 'program_title': tpl.program_title},
            request=request
        )
        return Response(self._serialize(tpl))

    def post(self, request):
        return self.put(request)


class AdminActivityLogsView(APIView):
    permission_classes = [IsAdminUserRole]

    def get(self, request):
        qs = ActivityLog.objects.select_related('actor').all()
        actor_filter = (request.query_params.get('actor') or '').strip()
        role_filter = (request.query_params.get('role') or '').strip()
        action_filter = (request.query_params.get('action') or '').strip()
        entity_filter = (request.query_params.get('entity_type') or request.query_params.get('entity') or '').strip()
        search_q = (request.query_params.get('q') or request.query_params.get('search') or '').strip()

        if actor_filter:
            qs = qs.filter(actor_username__icontains=actor_filter)
        if role_filter and role_filter.upper() != 'ALL':
            qs = qs.filter(actor_role__iexact=role_filter)
        if action_filter and action_filter.upper() != 'ALL':
            qs = qs.filter(action__icontains=action_filter)
        if entity_filter and entity_filter.upper() != 'ALL':
            qs = qs.filter(entity_type__icontains=entity_filter)
        if search_q:
            qs = qs.filter(
                Q(actor_username__icontains=search_q)
                | Q(action__icontains=search_q)
                | Q(entity_type__icontains=search_q)
                | Q(entity_id__icontains=search_q)
            )

        logs = qs[:200]
        data = [
            {
                'id': l.id,
                'actor': l.actor_username or (l.actor.username if l.actor else 'system'),
                'role': l.actor_role,
                'action': l.action,
                'entity': f"{l.entity_type} #{l.entity_id}".strip(' #'),
                'entity_type': l.entity_type,
                'entity_id': l.entity_id,
                'metadata': (
                    l.metadata.get('detail')
                    if isinstance(l.metadata, dict) and set(l.metadata.keys()) == {'detail'}
                    else str(l.metadata or '')
                ),
                'created_at': l.created_at.isoformat(),
            }
            for l in logs
        ]
        return Response(data)


def ensure_default_source_options():
    default_sources = [
        ('Direct DatGUC', 'DIRECT_DATGUC', 'Direct DatGUC university/campus placement intake'),
        ('BEAT', 'BEAT', 'BEAT structured cohort intake (4×1-Month periods for Data Analytics)'),
    ]
    for s_name, s_code, s_desc in default_sources:
        SourceOption.objects.get_or_create(
            name=s_name,
            defaults={'code': s_code, 'description': s_desc, 'is_active': True}
        )


class AdminDepartmentViewSet(viewsets.ModelViewSet):
    """ADM-08: Admin-managed Department list."""
    serializer_class = InternDepartmentSerializer

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [permissions.IsAuthenticated()]
        return [IsAdminUserRole()]

    def get_queryset(self):
        ensure_default_departments_and_programs()
        return InternDepartment.objects.all().order_by('name')

    def perform_create(self, serializer):
        obj = serializer.save()
        record_activity_log(
            self.request.user, 'DEPARTMENT_CREATED', 'Department', obj.id,
            {'name': obj.name, 'code': obj.code},
            request=self.request
        )

    def perform_update(self, serializer):
        obj = serializer.save()
        record_activity_log(
            self.request.user, 'DEPARTMENT_UPDATED', 'Department', obj.id,
            {'name': obj.name, 'is_active': obj.is_active},
            request=self.request
        )

    def perform_destroy(self, instance):
        record_activity_log(
            self.request.user, 'DEPARTMENT_DELETED', 'Department', instance.id,
            {'name': instance.name},
            request=self.request
        )
        instance.delete()


class AdminSourceOptionViewSet(viewsets.ModelViewSet):
    """ADM-08: Admin-managed Source options list."""
    serializer_class = SourceOptionSerializer

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [permissions.IsAuthenticated()]
        return [IsAdminUserRole()]

    def get_queryset(self):
        ensure_default_source_options()
        return SourceOption.objects.all().order_by('name')

    def perform_create(self, serializer):
        obj = serializer.save()
        record_activity_log(
            self.request.user, 'SOURCE_OPTION_CREATED', 'SourceOption', obj.id,
            {'name': obj.name, 'code': obj.code},
            request=self.request
        )

    def perform_update(self, serializer):
        obj = serializer.save()
        record_activity_log(
            self.request.user, 'SOURCE_OPTION_UPDATED', 'SourceOption', obj.id,
            {'name': obj.name, 'is_active': obj.is_active},
            request=self.request
        )

    def perform_destroy(self, instance):
        record_activity_log(
            self.request.user, 'SOURCE_OPTION_DELETED', 'SourceOption', instance.id,
            {'name': instance.name},
            request=self.request
        )
        instance.delete()


# --- Phase 10: Private Authorised File Storage Endpoints (Rule 10) ---

class PrivateProjectFileDownloadView(APIView):
    """
    Rule 10: Serves Project instruction PDFs and dataset files ONLY via authorised endpoints.
    Allowed: Admin, HR, Mentor, or an Intern explicitly assigned to this project.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk, file_kind='instruction_pdf'):
        import mimetypes
        import os as _os
        project = get_object_or_404(Project, pk=pk)
        user = request.user

        if user.role == UserRole.INTERN:
            is_assigned = ProjectAssignment.objects.filter(project=project, intern=user).exists()
            if not is_assigned:
                return Response(
                    {'detail': 'You are only authorised to download files for projects assigned to you.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        file_field = project.instruction_pdf if file_kind == 'instruction_pdf' else project.data_source_file
        if not file_field:
            return Response({'detail': 'Requested file is not attached to this project.'}, status=status.HTTP_404_NOT_FOUND)

        file_field.open('rb')
        data = file_field.read()
        file_field.close()
        filename = _os.path.basename(file_field.name)
        mime_type = mimetypes.guess_type(filename)[0] or 'application/octet-stream'
        response = HttpResponse(data, content_type=mime_type)
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        response['X-Content-Type-Options'] = 'nosniff'
        return response


class PrivateSubmissionDownloadView(APIView):
    """
    Rule 10: Serves Intern submission files ONLY via authorised endpoints.
    Allowed: Admin, HR, owning Intern, or assigned Mentor (including cross-mentor grants).
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        import mimetypes
        import os as _os
        sub = get_object_or_404(Submission.objects.select_related('assignment', 'assignment__intern'), pk=pk)
        user = request.user

        if user.role == UserRole.INTERN and sub.assignment.intern_id != user.id:
            return Response(
                {'detail': 'You are only authorised to download your own submissions.'},
                status=status.HTTP_403_FORBIDDEN
            )
        if user.role == UserRole.MENTOR:
            allowed_ids = get_authorized_owner_mentor_ids(user)
            if sub.assignment.mentor_id not in allowed_ids and sub.assignment.intern.assigned_mentor_id not in allowed_ids:
                return Response({'detail': 'Access denied to this submission.'}, status=status.HTTP_403_FORBIDDEN)

        if not sub.submission_file:
            return Response({'detail': 'No file attached to this submission version.'}, status=status.HTTP_404_NOT_FOUND)

        sub.submission_file.open('rb')
        data = sub.submission_file.read()
        sub.submission_file.close()
        filename = _os.path.basename(sub.submission_file.name)
        mime_type = mimetypes.guess_type(filename)[0] or 'application/octet-stream'
        response = HttpResponse(data, content_type=mime_type)
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        response['X-Content-Type-Options'] = 'nosniff'
        return response





