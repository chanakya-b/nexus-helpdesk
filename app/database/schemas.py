"""Pydantic argument/result schemas shared by the MCP tools."""
from __future__ import annotations

import re
from datetime import date

from pydantic import BaseModel, Field, field_validator, model_validator

EMP_ID_RE = re.compile(r"^E\d{3,6}$")


class EmployeeArg(BaseModel):
    employee_id: str = Field(description="Employee ID such as E102")

    @field_validator("employee_id")
    @classmethod
    def _valid(cls, v: str) -> str:
        v = v.strip().upper()
        if not EMP_ID_RE.match(v):
            raise ValueError("employee_id must look like E102")
        return v


class AttendanceArgs(EmployeeArg):
    start_date: date | None = None
    end_date: date | None = None
    month: str | None = Field(default=None, description="YYYY-MM")

    @field_validator("month")
    @classmethod
    def _month(cls, v):
        if v is not None and not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", v):
            raise ValueError("month must be YYYY-MM")
        return v

    @model_validator(mode="after")
    def _range(self):
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("start_date after end_date")
        return self


class TicketArgs(BaseModel):
    category: str
    description: str = Field(min_length=5, max_length=2000)
    priority: str = "medium"

    @field_validator("category")
    @classmethod
    def _cat(cls, v):
        v = v.strip().upper()
        if v not in ("HR", "IT"):
            raise ValueError("category must be HR or IT")
        return v

    @field_validator("priority")
    @classmethod
    def _prio(cls, v):
        v = v.strip().lower()
        if v not in ("low", "medium", "high", "urgent"):
            raise ValueError("priority must be low, medium, high or urgent")
        return v
