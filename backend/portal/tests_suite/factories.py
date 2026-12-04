"""
Factory Boy model factories for all Beat Internship Portal entities.
"""
from datetime import date, time, timedelta
import factory
from django.utils import timezone
from portal.models import (
    User, UserRole, InternDepartment, SourceOption, InternshipStructure,
    InternshipPeriod, Project, ProjectAssignment, ProjectAssignmentStatus,
    Submission, Evaluation, ExtensionRequest, PresentationSchedule,
    Certificate, StaffAttendance,
)


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User
        skip_postgeneration_save = True

    username = factory.Sequence(lambda n: f"user_{n}")
    email = factory.Sequence(lambda n: f"user_{n}@beat.test")
    first_name = factory.Sequence(lambda n: f"First{n}")
    last_name = factory.Sequence(lambda n: f"Last{n}")
    role = UserRole.INTERN
    is_active = True
    must_change_password = False

    @factory.post_generation
    def password(self, create, extracted, **kwargs):
        pwd = extracted or "BeatPass123"
        self.set_password(pwd)
        if create:
            self.save(update_fields=["password"])


class AdminFactory(UserFactory):
    username = factory.Sequence(lambda n: f"admin_{n}")
    email = factory.Sequence(lambda n: f"admin_{n}@beat.test")
    role = UserRole.ADMIN
    is_staff = True
    is_superuser = True


class HRFactory(UserFactory):
    username = factory.Sequence(lambda n: f"hr_{n}")
    email = factory.Sequence(lambda n: f"hr_{n}@beat.test")
    role = UserRole.HR


class MentorFactory(UserFactory):
    username = factory.Sequence(lambda n: f"mentor_{n}")
    email = factory.Sequence(lambda n: f"mentor_{n}@beat.test")
    role = UserRole.MENTOR


class InternFactory(UserFactory):
    username = factory.Sequence(lambda n: f"intern_{n}")
    email = factory.Sequence(lambda n: f"intern_{n}@beat.test")
    role = UserRole.INTERN
    department = "Data Analytics"
    source = "Direct DatGUC"
    duration = "2 Months"
    internship_duration = "2 Months"
    joining_date = factory.LazyFunction(lambda: timezone.localdate(timezone.now()))
    start_date = factory.LazyFunction(lambda: timezone.localdate(timezone.now()))
    is_active_intern = True
    intern_status = "Active"


class DepartmentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = InternDepartment
        django_get_or_create = ("name",)

    name = factory.Sequence(lambda n: f"Department {n}")
    code = factory.Sequence(lambda n: f"DEPT{n}")
    is_active = True


class SourceOptionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = SourceOption
        django_get_or_create = ("name",)

    name = factory.Sequence(lambda n: f"Source {n}")
    code = factory.Sequence(lambda n: f"SRC{n}")
    is_active = True


class InternshipStructureFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = InternshipStructure
        django_get_or_create = ("department", "source")

    department = "Data Analytics"
    source = "Direct DatGUC"
    total_duration_months = 2
    total_duration = "2 Months"
    number_of_projects = 2
    is_active = True


class ProjectFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Project

    title = factory.Sequence(lambda n: f"Analytics Project {n}")
    instructions = "Analyze dataset and submit summary report."
    tools_used = factory.LazyFunction(lambda: ["Python", "SQL"])
    department = "Data Analytics"
    duration_value = 2
    duration_unit = "weeks"
    duration_months = 1
    created_by = factory.SubFactory(MentorFactory)


class ProjectAssignmentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ProjectAssignment

    project = factory.SubFactory(ProjectFactory)
    intern = factory.SubFactory(InternFactory)
    mentor = factory.SubFactory(MentorFactory)
    assigned_date = factory.LazyFunction(lambda: timezone.localdate(timezone.now()))
    due_date = factory.LazyFunction(lambda: timezone.localdate(timezone.now()) + timedelta(days=14))
    status = ProjectAssignmentStatus.ASSIGNED


class SubmissionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Submission

    assignment = factory.SubFactory(ProjectAssignmentFactory)
    submitted_by = factory.LazyAttribute(lambda o: o.assignment.intern)
    submission_notes = "Initial submission notes"


class EvaluationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Evaluation

    assignment = factory.SubFactory(ProjectAssignmentFactory)
    evaluated_by = factory.LazyAttribute(lambda o: o.assignment.mentor)
    score = 88
    feedback = "Good analytical depth."
    decision = Evaluation.EvaluationDecision.COMPLETED


class ExtensionRequestFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ExtensionRequest

    assignment = factory.SubFactory(ProjectAssignmentFactory)
    intern = factory.LazyAttribute(lambda o: o.assignment.intern)
    reason = "Additional data cleaning required"
    requested_date = factory.LazyAttribute(lambda o: o.assignment.due_date + timedelta(days=5))
    status = ExtensionRequest.RequestStatus.PENDING


class PresentationScheduleFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = PresentationSchedule

    intern = factory.SubFactory(InternFactory)
    project = factory.SubFactory(ProjectFactory)
    mentor = factory.SubFactory(MentorFactory)
    presentation_date = factory.LazyFunction(lambda: timezone.localdate(timezone.now()) + timedelta(days=3))
    presentation_time = time(11, 0)
    google_meet_link = "https://meet.google.com/beat-demo-123"
    status = PresentationSchedule.PresentationStatus.SCHEDULED


class CertificateFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Certificate

    intern = factory.SubFactory(InternFactory)
    status = "PENDING"


class StaffAttendanceFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = StaffAttendance

    user = factory.SubFactory(MentorFactory)
    role = factory.LazyAttribute(lambda o: o.user.role)
    date = factory.LazyFunction(lambda: timezone.localdate(timezone.now()))
    punch_in_time = factory.LazyFunction(timezone.now)
    status = StaffAttendance.AttendanceStatus.PRESENT
