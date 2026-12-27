"""Idempotent synthetic seed data. Every person, ID and email here is fictional."""
from __future__ import annotations

import random
from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import Attendance, Employee, ITAsset, LeaveBalance

EMPLOYEES = [
    ("E101", "Aarav Mehta", "Engineering", "Software Engineer", "employee", "active"),
    ("E102", "Priya Nair", "Engineering", "Senior Software Engineer", "employee", "active"),
    ("E103", "Rohan Iyer", "Sales", "Account Executive", "employee", "active"),
    ("E104", "Meera Kapoor", "HR", "People Operations Manager", "admin", "active"),
    ("E105", "Vikram Rao", "IT", "IT Support Engineer", "employee", "active"),
    ("E106", "Sana Khan", "Sales", "Sales Manager", "employee", "active"),
    ("E107", "Karthik Menon", "IT", "Systems Administrator", "employee", "active"),
    ("E108", "Neha Joshi", "HR", "HR Associate", "employee", "inactive"),
]
LEAVE = {  # annual, sick
    "E101": (14.5, 8), "E102": (11.5, 10), "E103": (6.0, 7), "E104": (9.0, 10),
    "E105": (3.5, 5), "E106": (0.5, 9), "E107": (12.0, 10), "E108": (0.0, 0),
}
ASSETS = [
    ("E101", "Laptop", "NS-LT-1001", "assigned", date(2024, 3, 4)),
    ("E101", "Monitor", "NS-MN-2001", "assigned", date(2024, 3, 4)),
    ("E102", "Laptop", "NS-LT-1002", "assigned", date(2023, 8, 21)),
    ("E103", "Laptop", "NS-LT-1003", "assigned", date(2025, 1, 13)),
    ("E103", "Phone", "NS-PH-3001", "assigned", date(2025, 1, 13)),
    ("E104", "Laptop", "NS-LT-1004", "assigned", date(2022, 11, 7)),
    ("E105", "Laptop", "NS-LT-1005", "in_repair", date(2023, 5, 15)),
    ("E106", "Laptop", "NS-LT-1006", "assigned", date(2024, 9, 2)),
    ("E107", "Laptop", "NS-LT-1007", "assigned", date(2024, 6, 17)),
    ("E107", "Phone", "NS-PH-3002", "assigned", date(2024, 6, 17)),
    ("E108", "Laptop", "NS-LT-1008", "returned", date(2023, 2, 1)),
]


def _last_weekdays(n: int, end: date) -> list[date]:
    out, d = [], end
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d -= timedelta(days=1)
    return sorted(out)


def seed(session: Session, today: date | None = None) -> dict[str, int]:
    today = today or date.today()
    counts = {"employees": 0, "leave": 0, "attendance": 0, "assets": 0}
    for eid, name, dept, desig, role, status in EMPLOYEES:
        if session.get(Employee, eid) is None:
            email = name.lower().replace(" ", ".") + "@northstar-demo.example"
            session.add(Employee(employee_id=eid, name=name, department=dept, designation=desig,
                                 email=email, employment_status=status, role=role))
            counts["employees"] += 1
    session.flush()
    for eid, (a, s) in LEAVE.items():
        if session.get(LeaveBalance, eid) is None:
            session.add(LeaveBalance(employee_id=eid, annual_leave=a, sick_leave=s, last_updated=today))
            counts["leave"] += 1
    for eid, *_ in EMPLOYEES:
        if session.scalar(select(Attendance.attendance_id).where(Attendance.employee_id == eid).limit(1)):
            continue
        rng = random.Random(f"att-{eid}")
        for d in _last_weekdays(30, today):
            r = rng.random()
            if r < 0.08:
                status, cin, cout = "absent", None, None
            elif r < 0.25:
                status = "late"
                cin = time(9, rng.randint(45, 59)) if rng.random() < .5 else time(10, rng.randint(0, 30))
                cout = time(18, rng.randint(0, 40))
            elif r < 0.45:
                status, cin, cout = "remote", time(9, rng.randint(15, 30)), time(18, rng.randint(0, 20))
            else:
                status, cin, cout = "present", time(9, rng.randint(10, 30)), time(18, rng.randint(0, 30))
            session.add(Attendance(employee_id=eid, attendance_date=d, check_in=cin, check_out=cout, status=status))
            counts["attendance"] += 1
    for eid, dtype, tag, status, assigned in ASSETS:
        if session.scalar(select(ITAsset.asset_id).where(ITAsset.asset_tag == tag)) is None:
            session.add(ITAsset(employee_id=eid, device_type=dtype, asset_tag=tag, device_status=status,
                                assigned_date=assigned))
            counts["assets"] += 1
    session.commit()
    return counts
