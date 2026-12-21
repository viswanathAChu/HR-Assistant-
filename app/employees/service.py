
from sqlalchemy import text

from app.database import get_engine


def get_employee_by_id(employee_id: str):
    """
    Retrieve employee information and department name
    from Azure SQL Database.
    """

    query = text("""
        SELECT TOP (1)
            e.employee_id,
            e.first_name,
            e.last_name,
            CONCAT(
                COALESCE(e.first_name, ''),
                ' ',
                COALESCE(e.last_name, '')
            ) AS employee_name,
            e.work_email,
            e.designation,
            e.department_id,
            d.department_name,
            e.manager_employee_id,
            e.location_city,
            e.location_state,
            e.country,
            e.employment_type,
            e.joining_date,
            e.employment_status
        FROM dbo.employees AS e
        LEFT JOIN dbo.departments AS d
            ON e.department_id = d.department_id
        WHERE e.employee_id = :employee_id
    """)

    with get_engine().connect() as connection:
        result = connection.execute(
            query,
            {"employee_id": employee_id}
        )

        row = result.mappings().first()

        return dict(row) if row else None
