"""
Pytest fixtures for role-authenticated API clients, seeded structures, and test isolation.
"""
import pytest
from django.core.cache import cache
from django.core import mail
from rest_framework.test import APIClient

from portal.models import InternshipStructure, SourceOption, InternDepartment
from .factories import AdminFactory, HRFactory, MentorFactory, InternFactory


@pytest.fixture(autouse=True)
def reset_cache_and_mail():
    cache.clear()
    mail.outbox.clear()
    yield
    cache.clear()
    mail.outbox.clear()


@pytest.fixture
def seeded_structures(db):
    """Seeds the 6 canonical departments, source options, and InternshipStructure rows."""
    for name, code in [
        ("HR Analytics", "HRA"),
        ("Data Analytics", "DA"),
        ("Data Science", "DS"),
        ("Financial Analytics", "FA"),
        ("Healthcare Analytics", "HCA"),
        ("Other", "OTH"),
    ]:
        InternDepartment.objects.get_or_create(name=name, defaults={"code": code, "is_active": True})

    for name, code in [
        ("Direct", "DIR"),
        ("Direct DatGUC", "DIRECT_DATGUC"),
        ("BEAT", "BEAT"),
    ]:
        SourceOption.objects.get_or_create(name=name, defaults={"code": code, "is_active": True})

    rows = [
        ("Data Analytics", "BEAT", 4, 4),
        ("Data Analytics", "Direct DatGUC", 2, 2),
        ("Data Analytics", "Direct", 2, 2),
        ("HR Analytics", "ALL", 2, 2),
        ("Data Science", "ALL", 3, 3),
        ("Financial Analytics", "ALL", 2, 2),
        ("Healthcare Analytics", "ALL", 2, 2),
        ("Other", "ALL", 1, 1),
    ]
    created = []
    for dept, src, months, num_proj in rows:
        obj, _ = InternshipStructure.objects.update_or_create(
            department=dept,
            source=src,
            defaults={
                "total_duration_months": months,
                "total_duration": f"{months} {'Month' if months == 1 else 'Months'}",
                "number_of_projects": num_proj,
                "is_active": True,
            },
        )
        created.append(obj)
    return created


@pytest.fixture
def admin_user(db):
    return AdminFactory()


@pytest.fixture
def hr_user(db):
    return HRFactory()


@pytest.fixture
def mentor_user(db):
    return MentorFactory()


@pytest.fixture
def mentor2_user(db):
    return MentorFactory()


@pytest.fixture
def intern_user(db, mentor_user):
    return InternFactory(assigned_mentor=mentor_user)


@pytest.fixture
def intern2_user(db, mentor2_user):
    return InternFactory(assigned_mentor=mentor2_user)


@pytest.fixture
def anon_client():
    return APIClient()


@pytest.fixture
def admin_client(admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    return client


@pytest.fixture
def hr_client(hr_user):
    client = APIClient()
    client.force_authenticate(user=hr_user)
    return client


@pytest.fixture
def mentor_client(mentor_user):
    client = APIClient()
    client.force_authenticate(user=mentor_user)
    return client


@pytest.fixture
def mentor2_client(mentor2_user):
    client = APIClient()
    client.force_authenticate(user=mentor2_user)
    return client


@pytest.fixture
def intern_client(intern_user):
    client = APIClient()
    client.force_authenticate(user=intern_user)
    return client


@pytest.fixture
def intern2_client(intern2_user):
    client = APIClient()
    client.force_authenticate(user=intern2_user)
    return client
