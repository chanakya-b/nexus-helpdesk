"""SQLAlchemy models for the Nexus employee database (synthetic data only)."""
from __future__ import annotations

from datetime import date, datetime, time

from sqlalchemy import (CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, Numeric, String, Text,
                        Time, func)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Employee(Base):
    __tablename__ = "employees"
    employee_id: Mapped[str] = mapped_column(String(10), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    department: Mapped[str] = mapped_column(String(50), nullable=False)
    designation: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    employment_status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="employee")
    __table_args__ = (
        CheckConstraint("employment_status IN ('active','inactive')", name="ck_emp_status"),
        CheckConstraint("role IN ('employee','admin')", name="ck_emp_role"),
    )


class LeaveBalance(Base):
    __tablename__ = "leave_balances"
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.employee_id"), primary_key=True)
    annual_leave: Mapped[float] = mapped_column(Numeric(5, 1), nullable=False)
    sick_leave: Mapped[float] = mapped_column(Numeric(5, 1), nullable=False)
    last_updated: Mapped[date] = mapped_column(Date, nullable=False, server_default=func.current_date())
    __table_args__ = (
        CheckConstraint("annual_leave >= 0", name="ck_annual_nonneg"),
        CheckConstraint("sick_leave >= 0", name="ck_sick_nonneg"),
    )


class Attendance(Base):
    __tablename__ = "attendance"
    attendance_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.employee_id"), nullable=False)
    attendance_date: Mapped[date] = mapped_column(Date, nullable=False)
    check_in: Mapped[time | None] = mapped_column(Time)
    check_out: Mapped[time | None] = mapped_column(Time)
    status: Mapped[str] = mapped_column(String(10), nullable=False)
    __table_args__ = (
        CheckConstraint("status IN ('present','late','absent','remote')", name="ck_att_status"),
        Index("uq_att_emp_date", "employee_id", "attendance_date", unique=True),
    )


class ITAsset(Base):
    __tablename__ = "it_assets"
    asset_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.employee_id"), nullable=False, index=True)
    device_type: Mapped[str] = mapped_column(String(40), nullable=False)
    asset_tag: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    device_status: Mapped[str] = mapped_column(String(20), nullable=False)
    assigned_date: Mapped[date] = mapped_column(Date, nullable=False)
    __table_args__ = (
        CheckConstraint("device_status IN ('assigned','in_repair','lost','returned')", name="ck_asset_status"),
    )


class Ticket(Base):
    __tablename__ = "tickets"
    ticket_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.employee_id"), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(10), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(10), nullable=False, default="medium")
    status: Mapped[str] = mapped_column(String(15), nullable=False, default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    __table_args__ = (
        CheckConstraint("category IN ('HR','IT')", name="ck_ticket_cat"),
        CheckConstraint("priority IN ('low','medium','high','urgent')", name="ck_ticket_prio"),
        CheckConstraint("status IN ('open','in_progress','resolved','closed')", name="ck_ticket_status"),
    )
