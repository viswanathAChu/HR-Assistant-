
# Import APIRouter to create separate API routes for employee management.
# HTTPException is used to return appropriate HTTP error responses.
from fastapi import APIRouter, HTTPException

# Import text() to execute raw SQL queries using SQLAlchemy.
from sqlalchemy import text

# Import the database engine to establish connections with MySQL.
from app.database.connection import engine


# ---------------------------------------------------------
# 1. INITIALIZE EMPLOYEE MANAGEMENT ROUTER
# ---------------------------------------------------------

# Create an API router for employee-related operations.
# prefix="/employees" means all endpoints will start with /employees.
# tags groups these endpoints under Employee Management in Swagger UI.
router = APIRouter(
    prefix="/employees",
    tags=["Employee Management"]
)


# ---------------------------------------------------------
# 2. GET EMPLOYEE DETAILS BY EMPLOYEE ID
# ---------------------------------------------------------

# HTTP GET endpoint to retrieve a specific employee's information.
# Example API: GET /employees/EMP001
@router.get("/{employee_id}")
def get_employee(employee_id: str):

    # SQL query to retrieve employee details from the employees table.
    # The employee_id parameter is passed dynamically to prevent SQL injection.
    query = text("""
        SELECT
            employee_id,
            first_name,
            last_name,
            work_email,
            department_id,
            designation,
            manager_employee_id,
            location_city,
            location_state,
            country,
            employment_type,
            joining_date,
            employment_status
        FROM employees
        WHERE employee_id = :employee_id
    """)

    # Establish a database connection.
    # Execute the SQL query using the provided employee ID.
    # mappings() converts the result into dictionary-like rows.
    # first() retrieves the first matching employee record.
    with engine.connect() as connection:
        result = connection.execute(
            query,
            {"employee_id": employee_id}
        ).mappings().first()

    # Check whether the employee exists in the database.
    # If no matching record is found, return HTTP 404.
    if not result:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    # Convert the database result into a Python dictionary.
    # Return employee details as a JSON response.
    return dict(result)


# ---------------------------------------------------------
# 3. GET ALL EMPLOYEES
# ---------------------------------------------------------

# HTTP GET endpoint to retrieve all employee records.
# Example API: GET /employees/
@router.get("/")
def get_all_employees():

    # SQL query to retrieve basic information about all employees.
    # ORDER BY employee_id sorts the records by employee ID.
    query = text("""
        SELECT
            employee_id,
            first_name,
            last_name,
            work_email,
            department_id,
            designation,
            employment_status
        FROM employees
        ORDER BY employee_id
    """)

    # Establish a database connection.
    # Execute the query and retrieve all employee records.
    with engine.connect() as connection:
        results = connection.execute(query).mappings().all()

    # Return the total number of employees and their details.
    # Each database record is converted into a Python dictionary.
    return {
        "total_employees": len(results),
        "employees": [dict(row) for row in results]
    }


# ---------------------------------------------------------
# 4. GET EMPLOYEE LEAVE HISTORY
# ---------------------------------------------------------

# HTTP GET endpoint to retrieve the leave history of an employee.
# Example API: GET /employees/EMP001/leaves
@router.get("/{employee_id}/leaves")
def get_employee_leaves(employee_id: str):

    # SQL query to retrieve leave-related information.
    # The query fetches all leave requests associated with the employee.
    # ORDER BY request_date DESC displays the latest requests first.
    query = text("""
        SELECT
            leave_id,
            leave_type,
            start_date,
            end_date,
            days_requested,
            request_date,
            approval_status
        FROM leave_requests
        WHERE employee_id = :employee_id
        ORDER BY request_date DESC
    """)

    # Establish a database connection.
    # Execute the query using the employee ID.
    # Retrieve all matching leave records.
    with engine.connect() as connection:
        results = connection.execute(
            query,
            {"employee_id": employee_id}
        ).mappings().all()

    # Check whether the employee has any leave requests.
    # If no records exist, return an empty leave history.
    if not results:
        return {
            "employee_id": employee_id,
            "total_requests": 0,
            "leaves": []
        }

    # Return the employee ID, total number of leave requests,
    # and complete leave history as a JSON response.
    return {
        "employee_id": employee_id,
        "total_requests": len(results),
        "leaves": [dict(row) for row in results]
    }
