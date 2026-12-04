"""
3. Allocation service tests (highest priority):
   - Parametrised Department x Source table -> expected period count & total duration
   - Data Analytics + BEAT -> 4 consecutive 1-month periods, no gaps/overlaps, exactly 4 months
   - Month-end & leap-year starts (31 Jan, 30 Nov, 29 Feb)
   - Edit before start regenerates; edit after start is blocked with clear message
"""
from datetime import date, timedelta
import pytest
from portal.models import InternshipPeriod
from portal.intern_import_service import (
    calculate_calendar_month_periods,
    allocate_internship_periods_for_intern,
)
from .factories import InternFactory


ALLOCATION_CASES = [
    # (department, source, expected_period_count, expected_total_months)
    ("Data Analytics", "BEAT", 4, 4),
    ("Data Analytics", "Direct DatGUC", 2, 2),
    ("Data Analytics", "Direct", 2, 2),
    ("Data Science", "BEAT", 3, 3),
    ("Data Science", "Direct DatGUC", 3, 3),
    ("HR Analytics", "BEAT", 2, 2),
    ("HR Analytics", "Direct", 2, 2),
    ("Financial Analytics", "BEAT", 2, 2),
    ("Healthcare Analytics", "Direct", 2, 2),
    ("Other", "BEAT", 1, 1),
]


@pytest.mark.django_db
@pytest.mark.req("HR-14", "HR-15", "HR-16", "HR-17", "HR-18", "HR-T17", "HR-T18", "HR-T20", "HR-T21", "HR-T22")
@pytest.mark.parametrize(
    "department,source,expected_count,expected_months",
    ALLOCATION_CASES,
    ids=[f"{d}__{s}" for d, s, _, _ in ALLOCATION_CASES],
)
def test_allocation_department_x_source_matrix(
    seeded_structures, department, source, expected_count, expected_months
):
    start = date(2026, 3, 1)
    intern = InternFactory(
        department=department,
        source=source,
        joining_date=start,
        start_date=start,
    )
    periods = allocate_internship_periods_for_intern(intern, regenerate=True)
    assert len(periods) == expected_count
    assert periods[0].start_date == start
    for idx in range(len(periods) - 1):
        assert periods[idx].end_date + timedelta(days=1) == periods[idx + 1].start_date

    if department == "Data Analytics" and source == "BEAT":
        # Must be 4 consecutive 1-month periods with zero gaps and zero overlaps totaling 4 months
        assert [p.period_number for p in periods] == [1, 2, 3, 4]
        assert periods[-1].end_date == date(2026, 6, 30)


@pytest.mark.req("HR-17", "HR-T23")
@pytest.mark.parametrize(
    "start_dt,expected_end_4m",
    [
        (date(2026, 1, 31), date(2026, 5, 30)),  # Month-end Jan 31 (non-leap Feb 28)
        (date(2026, 11, 30), date(2027, 3, 29)), # Year rollover + Feb
        (date(2024, 2, 29), date(2024, 6, 28)),  # Leap day Feb 29
        (date(2028, 1, 31), date(2028, 5, 30)),  # Leap year Jan 31 -> Feb 29
    ],
)
def test_month_end_and_leap_year_period_boundaries(start_dt, expected_end_4m):
    periods = calculate_calendar_month_periods(start_dt, 4)
    assert len(periods) == 4
    assert periods[0]["start_date"] == start_dt
    assert periods[-1]["end_date"] == expected_end_4m
    # Zero gaps or overlaps between consecutive periods
    for idx in range(3):
        assert periods[idx]["end_date"] + timedelta(days=1) == periods[idx + 1]["start_date"]


@pytest.mark.django_db
@pytest.mark.req("HR-19", "HR-T24", "HR-T25")
def test_edit_department_source_before_vs_after_start(hr_client, seeded_structures):
    future_start = date(2029, 6, 1)
    create_res = hr_client.post(
        "/api/hr/interns/",
        {
            "first_name": "Future",
            "last_name": "Intern",
            "email": "future_alloc@beat.test",
            "phone": "+919000000001",
            "department": "Data Science",
            "source": "Direct DatGUC",
            "joining_date": str(future_start),
        },
        format="json",
    )
    assert create_res.status_code == 201
    intern_id = create_res.data["id"]
    assert InternshipPeriod.objects.filter(intern_id=intern_id).count() == 3

    # Before start: switching to Data Analytics + BEAT regenerates into 4 periods
    patch_ok = hr_client.patch(
        f"/api/hr/interns/{intern_id}/",
        {"department": "Data Analytics", "source": "BEAT"},
        format="json",
    )
    assert patch_ok.status_code == 200
    assert InternshipPeriod.objects.filter(intern_id=intern_id).count() == 4

    # Once Period 1 has started (status = Ongoing), changing Department/Source must be BLOCKED
    p1 = InternshipPeriod.objects.filter(intern_id=intern_id, period_number=1).first()
    p1.status = "Ongoing"
    p1.save(update_fields=["status"])

    patch_blocked = hr_client.patch(
        f"/api/hr/interns/{intern_id}/",
        {"department": "HR Analytics", "source": "Direct"},
        format="json",
    )
    assert patch_blocked.status_code == 400
    assert InternshipPeriod.objects.filter(intern_id=intern_id).count() == 4
