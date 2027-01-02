import os
import re
import struct

from functools import lru_cache
from datetime import date

from sqlalchemy import create_engine, inspect, text, event
from sqlalchemy.engine import URL
from dotenv import load_dotenv
from azure.identity import AzureCliCredential

load_dotenv()


# ==========================================
# ENVIRONMENT CONFIGURATION
# ==========================================

def required_env(name: str) -> str:
    value = os.getenv(name)

    if not value:
        raise RuntimeError(
            f"Missing environment variable: {name}"
        )

    return value


# ==========================================
# AZURE SQL DATABASE CONNECTION
# ==========================================

@lru_cache(maxsize=1)
def get_engine():

    credential = AzureCliCredential()

    connection_url = URL.create(
        "mssql+pyodbc",
        host=required_env("AZURE_SQL_SERVER"),
        port=1433,
        database=required_env("AZURE_SQL_DATABASE"),
        query={
            "driver": "ODBC Driver 18 for SQL Server",
            "Encrypt": "yes",
            "TrustServerCertificate": "no",
        },
    )

    engine = create_engine(
        connection_url,
        pool_pre_ping=True,
        pool_recycle=1800,
    )

    @event.listens_for(engine, "do_connect")
    def provide_token(dialect, conn_rec, cargs, cparams):

        # Remove Trusted_Connection automatically added
        # by SQLAlchemy when using an access token.
        cargs[0] = re.sub(
            r";\s*Trusted_Connection\s*=\s*(?:yes|true)\b",
            "",
            cargs[0],
            flags=re.IGNORECASE,
        )

        # Obtain Azure SQL access token.
        access_token = credential.get_token(
            "https://database.windows.net/.default"
        ).token

        # Convert token to UTF-16-LE.
        token_bytes = access_token.encode("utf-16-le")

        token_struct = (
            struct.pack("=i", len(token_bytes))
            + token_bytes
        )

        # SQL_COPT_SS_ACCESS_TOKEN = 1256
        cparams["attrs_before"] = {
            1256: token_struct
        }

    return engine


# ==========================================
# DATABASE HEALTH CHECK
# ==========================================

def database_health():

    with get_engine().connect() as connection:

        return connection.execute(
            text("SELECT DB_NAME() AS database_name")
        ).mappings().one()


# ==========================================
# TABLE COLUMN VALIDATION
# ==========================================

def table_columns(table_name: str):

    allowed_tables = {
        "employees",
        "departments",
        "leave_records",
        "attendance",
        "payroll",
    }

    if table_name not in allowed_tables:
        raise ValueError("Invalid table")

    inspector = inspect(get_engine())

    if not inspector.has_table(
        table_name,
        schema="dbo"
    ):
        raise LookupError(
            f"Table dbo.{table_name} not found"
        )

    return inspector.get_columns(
        table_name,
        schema="dbo"
    )


# ==========================================
# GET EMPLOYEE DETAILS
# ==========================================

def get_employee(employee_id: str):

    table_columns("employees")

    with get_engine().connect() as connection:

        result = connection.execute(
            text("""
                SELECT TOP (1) *
                FROM dbo.employees
                WHERE employee_id = :employee_id
            """),
            {
                "employee_id": employee_id
            },
        )

        row = result.mappings().first()

        return dict(row) if row else None


# ==========================================
# GET EMPLOYEE RELATED RECORDS
# ==========================================

def get_employee_records(
    table_name: str,
    employee_id: str,
    limit: int = 100,
):

    columns = table_columns(table_name)

    column_names = {
        column["name"]
        for column in columns
    }

    if "employee_id" not in column_names:
        raise RuntimeError(
            f"employee_id column missing in {table_name}"
        )

    sql = text(
        f"""
            SELECT TOP (:limit) *
            FROM dbo.[{table_name}]
            WHERE employee_id = :employee_id
        """
    )

    with get_engine().connect() as connection:

        result = connection.execute(
            sql,
            {
                "limit": limit,
                "employee_id": employee_id,
            },
        )

        return [
            dict(row)
            for row in result.mappings().all()
        ]


# ==========================================
# CALCULATE WORKING DAYS
# ==========================================

def calculate_working_days(
    start_date: date,
    end_date: date
) -> int:

    """Count weekdays inclusively, excluding Saturday and Sunday."""

    total_days = 0

    current_day = start_date

    while current_day <= end_date:

        if current_day.weekday() < 5:
            total_days += 1

        current_day = date.fromordinal(
            current_day.toordinal() + 1
        )

    return total_days


# ==========================================
# CREATE LEAVE REQUEST
# ==========================================

def create_leave_request(
    employee_id: str,
    leave_type: str,
    start_date: date,
    end_date: date,
):

    allowed_leave_types = {
        "Casual Leave",
        "Earned Leave",
        "Sick Leave",
        "Unpaid Leave",
    }

    if leave_type not in allowed_leave_types:
        raise ValueError("Invalid leave type")

    if end_date < start_date:
        raise ValueError(
            "End date cannot be before start date"
        )

    days_requested = calculate_working_days(
        start_date,
        end_date,
    )

    if days_requested <= 0:
        raise ValueError(
            "The selected date range contains no working days"
        )

    engine = get_engine()

    # Use transaction and locking hints.
    with engine.begin() as connection:

        employee = connection.execute(
            text("""
                SELECT TOP (1) employee_id
                FROM dbo.employees
                WHERE employee_id = :employee_id
            """),
            {
                "employee_id": employee_id
            },
        ).first()

        if not employee:
            raise LookupError("Employee not found")

        max_number = connection.execute(
            text("""
                SELECT ISNULL(
                    MAX(
                        TRY_CONVERT(
                            INT,
                            SUBSTRING(leave_id, 4, 17)
                        )
                    ),
                    0
                )
                FROM dbo.leave_records
                WITH (UPDLOCK, HOLDLOCK)
                WHERE leave_id LIKE 'LEV%'
            """)
        ).scalar_one()

        leave_id = f"LEV{int(max_number) + 1:05d}"

        connection.execute(
            text("""
                INSERT INTO dbo.leave_records (
                    leave_id,
                    employee_id,
                    leave_type,
                    start_date,
                    end_date,
                    days_requested,
                    request_date,
                    approval_status,
                    approver_employee_id
                )
                VALUES (
                    :leave_id,
                    :employee_id,
                    :leave_type,
                    :start_date,
                    :end_date,
                    :days_requested,
                    :request_date,
                    :approval_status,
                    :approver_employee_id
                )
            """),
            {
                "leave_id": leave_id,
                "employee_id": employee_id,
                "leave_type": leave_type,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "days_requested": days_requested,
                "request_date": date.today().isoformat(),
                "approval_status": "Pending",
                "approver_employee_id": None,
            },
        )

    return {
        "leave_id": leave_id,
        "employee_id": employee_id,
        "leave_type": leave_type,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "days_requested": days_requested,
        "approval_status": "Pending",
    }


# ==========================================
# GET HR EMPLOYEE DETAILS
# ==========================================

def get_hr_employee(employee_id: str):

    """Return an active HR employee and their role."""

    with get_engine().connect() as connection:

        result = connection.execute(
            text("""
                SELECT TOP (1)
                    employee_id,
                    first_name,
                    last_name,
                    designation,
                    employment_status
                FROM dbo.employees
                WHERE employee_id = :employee_id
                  AND employment_status = 'Active'
                  AND (
                      designation LIKE '%HR Manager%'
                      OR designation LIKE '%HR Executive%'
                  )
            """),
            {
                "employee_id": employee_id
            },
        )

        row = result.mappings().first()

        return dict(row) if row else None


# ==========================================
# GET PENDING LEAVE REQUESTS
# ==========================================

def get_pending_leave_requests():

    """Get all pending leave applications for HR."""

    with get_engine().connect() as connection:

        result = connection.execute(
            text("""
                SELECT *
                FROM dbo.leave_records
                WHERE approval_status = 'Pending'
                ORDER BY request_date DESC, leave_id DESC
            """)
        )

        return [
            dict(row)
            for row in result.mappings().all()
        ]


# ==========================================
# APPROVE OR REJECT LEAVE REQUEST
# ==========================================

def update_leave_status(
    leave_id: str,
    approver_employee_id: str,
    new_status: str,
):

    """Approve or reject a pending leave request."""

    if new_status not in {"Approved", "Rejected"}:
        raise ValueError("Invalid leave status")

    with get_engine().begin() as connection:

        # Verify active HR Manager.
        approver = connection.execute(
            text("""
                SELECT TOP (1) employee_id
                FROM dbo.employees
                WHERE employee_id = :employee_id
                  AND employment_status = 'Active'
                  AND designation LIKE '%HR Manager%'
            """),
            {
                "employee_id": approver_employee_id
            },
        ).first()

        if not approver:
            raise PermissionError(
                "Only active HR Managers can approve or reject leave"
            )

        result = connection.execute(
            text("""
                UPDATE dbo.leave_records
                SET
                    approval_status = :new_status,
                    approver_employee_id = :approver_employee_id
                WHERE leave_id = :leave_id
                  AND approval_status = 'Pending'
            """),
            {
                "new_status": new_status,
                "approver_employee_id": approver_employee_id,
                "leave_id": leave_id,
            },
        )

        if result.rowcount == 0:

            existing = connection.execute(
                text("""
                    SELECT approval_status
                    FROM dbo.leave_records
                    WHERE leave_id = :leave_id
                """),
                {
                    "leave_id": leave_id
                },
            ).first()

            if not existing:
                raise LookupError(
                    "Leave application not found"
                )

            raise ValueError(
                f"Leave application is already {existing[0]}"
            )

    return {
        "leave_id": leave_id,
        "approval_status": new_status,
        "approver_employee_id": approver_employee_id,
    }

# ==========================================
# AUTHENTICATION / USER ADMINISTRATION
# ==========================================

def create_user_account(employee_id, full_name, email, password_hash, role):
    with get_engine().begin() as connection:
        connection.execute(
            text("""
                INSERT INTO dbo.users
                    (employee_id, full_name, email, password_hash, role, is_active)
                VALUES
                    (:employee_id, :full_name, :email, :password_hash, :role, 1)
            """),
            {
                "employee_id": employee_id,
                "full_name": full_name,
                "email": email,
                "password_hash": password_hash,
                "role": role,
            },
        )


def create_employee_record(data):
    # Columns are based on the employee table structure inspected in this project.
    with get_engine().begin() as connection:
        exists = connection.execute(
            text("SELECT 1 FROM dbo.employees WHERE employee_id = :employee_id"),
            {"employee_id": data["employee_id"]},
        ).first()
        if exists:
            raise ValueError("Employee ID already exists.")

        connection.execute(
            text("""
                INSERT INTO dbo.employees (
                    employee_id, first_name, last_name, work_email,
                    department_id, designation, manager_employee_id,
                    location_city, location_state, country,
                    employment_type, joining_date, employment_status
                )
                VALUES (
                    :employee_id, :first_name, :last_name, :work_email,
                    :department_id, :designation, :manager_employee_id,
                    :location_city, :location_state, :country,
                    :employment_type, :joining_date, :employment_status
                )
            """),
            data,
        )


def update_employee_record(employee_id, data):
    allowed = {
        "first_name", "last_name", "work_email", "department_id",
        "designation", "manager_employee_id", "location_city",
        "location_state", "country", "employment_type",
        "joining_date", "employment_status"
    }
    updates = {key: value for key, value in data.items() if key in allowed}
    if not updates:
        raise ValueError("No editable employee fields were supplied.")
    assignments = ", ".join(f"[{key}] = :{key}" for key in updates)
    updates["employee_id"] = employee_id
    with get_engine().begin() as connection:
        result = connection.execute(
            text(f"UPDATE dbo.employees SET {assignments} WHERE employee_id = :employee_id"),
            updates,
        )
        if result.rowcount == 0:
            raise LookupError("Employee not found.")


def get_current_published_agreement():
    with get_engine().connect() as connection:
        row = connection.execute(
            text("""
                SELECT TOP (1) agreement_id, version, title, content, published_at
                FROM dbo.user_agreements
                WHERE status = 'PUBLISHED'
                ORDER BY published_at DESC, agreement_id DESC
            """)
        ).mappings().first()
        return dict(row) if row else None


def user_accepted_agreement(user_id, agreement_id):
    with get_engine().connect() as connection:
        return connection.execute(
            text("""
                SELECT 1 FROM dbo.user_agreement_acceptance
                WHERE user_id = :user_id
                  AND agreement_id = :agreement_id
                  AND is_accepted = 1
            """),
            {"user_id": user_id, "agreement_id": agreement_id},
        ).first() is not None


def accept_user_agreement(user_id, agreement_id):
    with get_engine().begin() as connection:
        connection.execute(
            text("""
                MERGE dbo.user_agreement_acceptance AS target
                USING (SELECT :user_id AS user_id, :agreement_id AS agreement_id) AS source
                ON target.user_id = source.user_id
                   AND target.agreement_id = source.agreement_id
                WHEN MATCHED THEN
                    UPDATE SET is_accepted = 1, accepted_at = SYSUTCDATETIME()
                WHEN NOT MATCHED THEN
                    INSERT (user_id, agreement_id, is_accepted, accepted_at)
                    VALUES (source.user_id, source.agreement_id, 1, SYSUTCDATETIME());
            """),
            {"user_id": user_id, "agreement_id": agreement_id},
        )


def publish_user_agreement(created_by, version, title, content):
    with get_engine().begin() as connection:
        connection.execute(
            text("UPDATE dbo.user_agreements SET status = 'ARCHIVED' WHERE status = 'PUBLISHED'")
        )
        result = connection.execute(
            text("""
                INSERT INTO dbo.user_agreements
                    (version, title, content, status, created_by, published_at)
                VALUES
                    (:version, :title, :content, 'PUBLISHED', :created_by, SYSUTCDATETIME())
            """),
            {
                "version": version,
                "title": title,
                "content": content,
                "created_by": created_by,
            },
        )


# ==========================================
# LIVE HR CHATBOT QUERY HELPERS
# ==========================================

def get_active_employee_count():
    """Return the number of active employees."""
    with get_engine().connect() as connection:
        return int(connection.execute(
            text("""
                SELECT COUNT(*)
                FROM dbo.employees
                WHERE employment_status = 'Active'
            """)
        ).scalar_one())


def get_pending_leave_count():
    """Return the number of pending leave applications."""
    with get_engine().connect() as connection:
        return int(connection.execute(
            text("""
                SELECT COUNT(*)
                FROM dbo.leave_records
                WHERE approval_status = 'Pending'
            """)
        ).scalar_one())
