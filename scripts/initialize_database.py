"""Create the database, roles, schema and seed data. Idempotent. Run: python scripts/initialize_database.py"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.database.connection import admin_engine  # noqa: E402
from app.database.models import Base  # noqa: E402
from app.database.seed import seed  # noqa: E402


def _ident(name: str) -> str:
    if not name.replace("_", "").isalnum():
        raise ValueError(f"unsafe identifier: {name}")
    return name


def main() -> int:
    s = get_settings()
    db = _ident(s.postgres_db)
    ro, tw = _ident(s.db_readonly_user), _ident(s.db_ticket_writer_user)
    if not (s.db_readonly_password and s.db_ticket_writer_password):
        print("Set DB_READONLY_PASSWORD and DB_TICKET_WRITER_PASSWORD in .env first.")
        return 1

    eng = admin_engine("postgres", isolation_level="AUTOCOMMIT")
    with eng.connect() as c:
        if not c.scalar(text("SELECT 1 FROM pg_database WHERE datname=:d"), {"d": db}):
            c.execute(text(f'CREATE DATABASE "{db}"'))
            print("created database", db)
        for role, pw in ((ro, s.db_readonly_password), (tw, s.db_ticket_writer_password)):
            # CREATE/ALTER ROLE cannot take bind params for the password; use server-side format() with %L.
            stmt = (
                "DO $$ BEGIN "
                f"IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='{role}') THEN "
                f"EXECUTE format('CREATE ROLE {role} LOGIN PASSWORD %L', :pw); "
                f"ELSE EXECUTE format('ALTER ROLE {role} LOGIN PASSWORD %L', :pw); END IF; END $$"
            )
            c.execute(text(stmt.replace(":pw", "'" + pw.replace("'", "''") + "'")))
    eng.dispose()

    eng = admin_engine(db)
    Base.metadata.create_all(eng)
    with Session(eng) as session:
        print("seeded:", seed(session))
    with eng.begin() as c:
        c.execute(text(f'GRANT CONNECT ON DATABASE "{db}" TO {ro}, {tw}'))
        c.execute(text(f"GRANT USAGE ON SCHEMA public TO {ro}, {tw}"))
        c.execute(text(f"REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {ro}, {tw}"))
        c.execute(text(f"GRANT SELECT ON employees, leave_balances, attendance, it_assets TO {ro}"))
        c.execute(text(f"GRANT SELECT, INSERT ON tickets TO {tw}"))
        c.execute(text(f"GRANT SELECT ON employees TO {tw}"))  # FK check on insert needs REFERENCES-free read
    print("roles and grants applied")
    return 0


if __name__ == "__main__":
    sys.exit(main())
