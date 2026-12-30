import os
from app.database import get_engine
from app.security import hash_password
from sqlalchemy import text

employee_id = os.getenv("BOOTSTRAP_ADMIN_EMPLOYEE_ID")
password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD")

if not employee_id or not password:
    raise SystemExit("Set BOOTSTRAP_ADMIN_EMPLOYEE_ID and BOOTSTRAP_ADMIN_PASSWORD in your environment first.")

with get_engine().begin() as conn:
    employee = conn.execute(
        text("""
            SELECT TOP (1) employee_id, first_name, last_name, work_email, designation, employment_status
            FROM dbo.employees
            WHERE employee_id = :employee_id
        """),
        {"employee_id": employee_id},
    ).mappings().first()

    if not employee:
        raise SystemExit("Employee ID was not found in dbo.employees.")
    if employee["employment_status"] != "Active" or "HR Manager" not in (employee["designation"] or ""):
        raise SystemExit("Bootstrap account must belong to an active HR Manager employee record.")

    existing = conn.execute(
        text("SELECT user_id FROM dbo.users WHERE employee_id = :employee_id"),
        {"employee_id": employee_id},
    ).first()
    if existing:
        raise SystemExit("A login account already exists for this employee ID.")

    conn.execute(
        text("""
            INSERT INTO dbo.users
                (employee_id, full_name, email, password_hash, role, is_active)
            VALUES
                (:employee_id, :full_name, :email, :password_hash, 'HR_ADMIN', 1)
        """),
        {
            "employee_id": employee_id,
            "full_name": f"{employee['first_name']} {employee['last_name'] or ''}".strip(),
            "email": employee["work_email"],
            "password_hash": hash_password(password),
        },
    )

print("Initial HR Admin account created successfully.")
