'''
                departments.csv
import pandas as pd
from pathlib import Path

from app.database.connection import engine

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_DIR = BASE_DIR / "data" / "csv"


def import_departments():

    file = CSV_DIR / "departments.csv"
    df = pd.read_csv(file)

    print("Departments:", df.shape)
    print(df.head())

    df.to_sql(
        "departments",
        con=engine,
        if_exists="append",
        index=False
    )

    print("Departments imported successfully!")


if __name__ == "__main__":
    import_departments()'''

'''
              employees.csv
import pandas as pd
from pathlib import Path

from app.database.connection import engine

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_DIR = BASE_DIR / "data" / "csv"


def import_csv(file_name, table_name):

    file_path = CSV_DIR / file_name

    df = pd.read_csv(file_path)

    print(f"\nImporting {file_name}")
    print("Shape:", df.shape)
    print("Columns:", df.columns.tolist())

    df.to_sql(
        name=table_name,
        con=engine,
        if_exists="append",
        index=False
    )

    print(f"{table_name} imported successfully!")


if __name__ == "__main__":

    import_csv("employees.csv", "employees")'''

import pandas as pd
from pathlib import Path

from app.database.connection import engine

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_DIR = BASE_DIR / "data" / "csv"


def import_leave():

    file_path = CSV_DIR / "leave.csv"

    df = pd.read_csv(file_path)

    print("Leave CSV shape:", df.shape)
    print("Columns:", df.columns.tolist())

    # Convert date columns
    date_columns = [
        "start_date",
        "end_date",
        "request_date"
    ]

    for col in date_columns:
        df[col] = pd.to_datetime(
            df[col],
            errors="raise"
        ).dt.date

    # Validate required fields
    required_columns = [
        "leave_id",
        "employee_id",
        "leave_type",
        "start_date",
        "end_date",
        "days_requested",
        "request_date",
        "approval_status",
        "approver_employee_id"
    ]

    if list(df.columns) != required_columns:
        raise ValueError("CSV columns do not match expected structure")

    if df["leave_id"].duplicated().any():
        raise ValueError("Duplicate leave IDs found")

    if df["employee_id"].isna().any():
        raise ValueError("Missing employee IDs found")

    if (df["end_date"] < df["start_date"]).any():
        raise ValueError("Invalid leave date range found")

    # Verify referenced employees exist
    with engine.connect() as connection:

        employees = pd.read_sql(
            "SELECT employee_id FROM employees",
            connection
        )

    valid_ids = set(employees["employee_id"])

    missing_employees = (
        set(df["employee_id"]) - valid_ids
    )

    if missing_employees:
        raise ValueError(
            f"Unknown employee IDs: {missing_employees}"
        )

    # Import transactionally
    with engine.begin() as connection:

        existing_count = connection.exec_driver_sql(
            "SELECT COUNT(*) FROM leave_requests"
        ).scalar()

        if existing_count > 0:
            raise ValueError(
                "Leave table is not empty. Import cancelled."
            )

        df.to_sql(
            name="leave_requests",
            con=connection,
            if_exists="append",
            index=False
        )

    print("Leave records imported successfully!")
    print("Total records:", len(df))


if __name__ == "__main__":
    import_leave()