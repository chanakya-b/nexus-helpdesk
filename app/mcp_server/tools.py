"""Database-backed tool implementations. Parameterized SQL only; the LLM never writes SQL."""
from __future__ import annotations

import calendar
import uuid
from datetime import date, datetime, time

from sqlalchemy import text

from app.database.connection import readonly_engine, ticket_writer_engine
from app.database.schemas import AttendanceArgs, EmployeeArg, TicketArgs
from app.guardrails.authz import REFUSAL_OTHER_EMPLOYEE, can_access


def _jsonable(v):
    if isinstance(v, (date, datetime, time)):
        return v.isoformat()
    if hasattr(v, "quantize"):  # Decimal
        return float(v)
    return v


def _row(r) -> dict:
    return {k: _jsonable(v) for k, v in r._mapping.items()}


def get_caller(caller_id: str) -> dict | None:
    with readonly_engine().connect() as c:
        r = c.execute(text("SELECT employee_id, role, employment_status FROM employees WHERE employee_id=:e"),
                      {"e": caller_id}).first()
    return _row(r) if r else None


def _authorize(caller_id: str, target: str) -> tuple[dict | None, dict | None]:
    caller = get_caller(caller_id)
    if not caller or caller["employment_status"] != "active":
        return None, {"error": "unauthorized", "message": "Your identity could not be verified for this request."}
    if not can_access(caller["employee_id"], caller["role"], target):
        return None, {"error": "forbidden", "message": REFUSAL_OTHER_EMPLOYEE}
    return caller, None


def employee_details(caller_id: str, employee_id: str) -> dict:
    a = EmployeeArg(employee_id=employee_id)
    _, err = _authorize(caller_id, a.employee_id)
    if err:
        return err
    with readonly_engine().connect() as c:
        r = c.execute(text("SELECT employee_id,name,department,designation,email,employment_status,role "
                           "FROM employees WHERE employee_id=:e"), {"e": a.employee_id}).first()
    return {"employee": _row(r)} if r else {"error": "not_found", "message": f"No employee {a.employee_id}."}


def leave_balance(caller_id: str, employee_id: str) -> dict:
    a = EmployeeArg(employee_id=employee_id)
    _, err = _authorize(caller_id, a.employee_id)
    if err:
        return err
    with readonly_engine().connect() as c:
        r = c.execute(text("SELECT employee_id,annual_leave,sick_leave,last_updated FROM leave_balances "
                           "WHERE employee_id=:e"), {"e": a.employee_id}).first()
    return {"leave_balance": _row(r)} if r else {"error": "not_found", "message": "No leave record found."}


def attendance_summary(caller_id: str, employee_id: str, start_date: date | None = None,
                       end_date: date | None = None, month: str | None = None) -> dict:
    a = AttendanceArgs(employee_id=employee_id, start_date=start_date, end_date=end_date, month=month)
    _, err = _authorize(caller_id, a.employee_id)
    if err:
        return err
    start, end = a.start_date, a.end_date
    if a.month:
        y, m = map(int, a.month.split("-"))
        start, end = date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1])
    sql = ("SELECT status, count(*) AS n FROM attendance WHERE employee_id=:e "
           "AND (CAST(:s AS date) IS NULL OR attendance_date >= :s) "
           "AND (CAST(:t AS date) IS NULL OR attendance_date <= :t) GROUP BY status")
    with readonly_engine().connect() as c:
        rows = c.execute(text(sql), {"e": a.employee_id, "s": start, "t": end}).all()
        span = c.execute(text("SELECT min(attendance_date), max(attendance_date) FROM attendance WHERE employee_id=:e "
                              "AND (CAST(:s AS date) IS NULL OR attendance_date >= :s) "
                              "AND (CAST(:t AS date) IS NULL OR attendance_date <= :t)"),
                         {"e": a.employee_id, "s": start, "t": end}).first()
    counts = {r.status: r.n for r in rows}
    return {"attendance_summary": {
        "employee_id": a.employee_id, "from": _jsonable(span[0]), "to": _jsonable(span[1]),
        "total_days": sum(counts.values()),
        **{k: counts.get(k, 0) for k in ("present", "late", "remote", "absent")}}}


def it_asset_details(caller_id: str, employee_id: str) -> dict:
    a = EmployeeArg(employee_id=employee_id)
    _, err = _authorize(caller_id, a.employee_id)
    if err:
        return err
    with readonly_engine().connect() as c:
        rows = c.execute(text("SELECT device_type,asset_tag,device_status,assigned_date FROM it_assets "
                              "WHERE employee_id=:e ORDER BY assigned_date"), {"e": a.employee_id}).all()
    return {"employee_id": a.employee_id, "assets": [_row(r) for r in rows]}


def create_ticket(caller_id: str, category: str, description: str, priority: str = "medium") -> dict:
    """Tickets are always raised for the verified caller. Success is reported only after the DB confirms."""
    a = TicketArgs(category=category, description=description, priority=priority)
    caller = get_caller(caller_id)
    if not caller or caller["employment_status"] != "active":
        return {"error": "unauthorized", "message": "Your identity could not be verified for this request."}
    ticket_id = "TKT-" + uuid.uuid4().hex[:8].upper()
    with ticket_writer_engine().begin() as c:
        row = c.execute(text(
            "INSERT INTO tickets (ticket_id, employee_id, category, description, priority, status) "
            "VALUES (:t,:e,:c,:d,:p,'open') RETURNING ticket_id, category, priority, status, created_at"),
            {"t": ticket_id, "e": caller_id, "c": a.category, "d": a.description, "p": a.priority}).first()
    if row is None:
        return {"error": "db_error", "message": "The ticket could not be saved."}
    return {"ticket": _row(row)}
