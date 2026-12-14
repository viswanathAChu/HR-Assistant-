# Import required libraries

from pydantic import BaseModel
from datetime import date
from fastapi import APIRouter, HTTPException
from sqlalchemy import text
import uuid


# Import the MySQL database engine
from app.database.connection import engine


# Create a router for all leave management endpoints
router = APIRouter(
    prefix="/leave",
    tags=["Leave Management"]
)


# ==========================================================
# SECTION 1: LEAVE APPLICATION REQUEST SCHEMA
# ==========================================================

# Define the information required when an employee applies for leave.
# Pydantic automatically validates the incoming request data.

class LeaveApplication(BaseModel):
    employee_id: str
    leave_type: str
    start_date: date
    end_date: date
    days_requested: float


# ==========================================================
# SECTION 2: EMPLOYEE LEAVE BALANCE API
# ==========================================================

# Retrieve an employee's approved and pending leave usage.
# Annual entitlement is not configured yet, so remaining balance
# cannot currently be calculated.

@router.get("/balance/{employee_id}")
def get_leave_balance(employee_id: str):

    # SQL query to calculate approved and pending leave separately.
    query = text("""
        SELECT
            leave_type,

            SUM(
                CASE
                    WHEN approval_status = 'Approved'
                    THEN days_requested
                    ELSE 0
                END
            ) AS leave_used,

            SUM(
                CASE
                    WHEN approval_status = 'Pending'
                    THEN days_requested
                    ELSE 0
                END
            ) AS pending_leave

        FROM leave_requests

        WHERE employee_id = :employee_id

        GROUP BY leave_type
    """)

    # Execute the SQL query using the employee ID.
    with engine.connect() as connection:
        results = connection.execute(
            query,
            {"employee_id": employee_id}
        ).mappings().all()

    # Return the leave summary as a JSON response.
    return {
        "employee_id": employee_id,
        "leave_summary": [dict(row) for row in results],
        "entitlement_configured": False,
        "remaining_balance": None,
        "message": "Annual leave entitlement has not yet been configured."
    }


# ==========================================================
# SECTION 3: APPLY FOR LEAVE API
# ==========================================================

# Allow an employee to submit a new leave application.
# The application will initially have Pending status.

@router.post("/apply")
def apply_leave(request: LeaveApplication):

    # Validate that the end date is not before the start date.
    if request.end_date < request.start_date:
        raise HTTPException(
            status_code=400,
            detail="End date cannot be before start date"
        )

    # Ensure that the requested leave duration is positive.
    if request.days_requested <= 0:
        raise HTTPException(
            status_code=400,
            detail="Days requested must be greater than zero"
        )

    # Validate that the requested leave duration is reasonable.
    if request.days_requested > (
        request.end_date - request.start_date
    ).days + 1:
        raise HTTPException(
            status_code=400,
            detail="Requested days cannot exceed the calendar date range"
        )

    # Generate a unique ID for the new leave application.
    # UUID helps prevent duplicate leave request IDs.
    leave_id = f"NEW{uuid.uuid4().hex[:10].upper()}"

    # Start a database transaction.
    # If an error occurs, the transaction is rolled back.
    with engine.begin() as connection:

        # Check whether the employee exists in the employees table.
        employee = connection.execute(
            text("""
                SELECT employee_id
                FROM employees
                WHERE employee_id = :employee_id
            """),
            {
                "employee_id": request.employee_id
            }
        ).first()

        # Stop the application if the employee ID is invalid.
        if not employee:
            raise HTTPException(
                status_code=404,
                detail="Employee not found"
            )

        # Insert the new leave application into MySQL.
        # Every new application is assigned Pending status.
        connection.execute(
            text("""
                INSERT INTO leave_requests (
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
                    'Pending',
                    NULL
                )
            """),
            {
                "leave_id": leave_id,
                "employee_id": request.employee_id,
                "leave_type": request.leave_type,
                "start_date": request.start_date,
                "end_date": request.end_date,
                "days_requested": request.days_requested,
                "request_date": date.today()
            }
        )

    # Return a confirmation after the transaction commits.
    return {
        "message": "Leave application submitted successfully",
        "leave_id": leave_id,
        "employee_id": request.employee_id,
        "leave_type": request.leave_type,
        "days_requested": request.days_requested,
        "status": "Pending"
    }
# ==========================================================
# SECTION 4: HR APPROVAL REQUEST SCHEMA
# ==========================================================

# Define the information required from HR when processing
# an employee's leave application.

class LeaveApprovalRequest(BaseModel):
    approver_employee_id: str

    # ==========================================================
# SECTION 5: VIEW PENDING LEAVE APPLICATIONS
# ==========================================================

# Retrieve all leave applications that are waiting
# for HR approval.

@router.get("/pending")
def get_pending_leaves():

    # SQL query to retrieve pending applications.
    query = text("""
        SELECT
            leave_id,
            employee_id,
            leave_type,
            start_date,
            end_date,
            days_requested,
            request_date,
            approval_status
        FROM leave_requests
        WHERE approval_status = 'Pending'
        ORDER BY request_date ASC
    """)

    # Execute the query.
    with engine.connect() as connection:
        results = connection.execute(query).mappings().all()

    # Return pending applications.
    return {
        "total_pending_requests": len(results),
        "pending_requests": [dict(row) for row in results]
    }
# ==========================================================
# SECTION 6: APPROVE LEAVE APPLICATION
# ==========================================================

# Allow an authorized HR administrator to approve
# a pending employee leave application.

@router.put("/approve/{leave_id}")
def approve_leave(
    leave_id: str,
    request: LeaveApprovalRequest
):

    with engine.begin() as connection:

        # Verify that the approver exists in the employee database.
        approver = connection.execute(
            text("""
                SELECT employee_id
                FROM employees
                WHERE employee_id = :approver_id
            """),
            {
                "approver_id": request.approver_employee_id
            }
        ).first()

        if not approver:
            raise HTTPException(
                status_code=404,
                detail="Approver employee not found"
            )

        # Update the application only if its current status is Pending.
        result = connection.execute(
            text("""
                UPDATE leave_requests
                SET
                    approval_status = 'Approved',
                    approver_employee_id = :approver_id
                WHERE
                    leave_id = :leave_id
                    AND approval_status = 'Pending'
            """),
            {
                "leave_id": leave_id,
                "approver_id": request.approver_employee_id
            }
        )

        # Check whether an application was actually updated.
        if result.rowcount == 0:

            existing = connection.execute(
                text("""
                    SELECT leave_id
                    FROM leave_requests
                    WHERE leave_id = :leave_id
                """),
                {"leave_id": leave_id}
            ).first()

            if not existing:
                raise HTTPException(
                    status_code=404,
                    detail="Leave application not found"
                )

            raise HTTPException(
                status_code=409,
                detail="Leave application is not pending"
            )

    # Return approval confirmation.
    return {
        "message": "Leave application approved successfully",
        "leave_id": leave_id,
        "approver_employee_id": request.approver_employee_id,
        "status": "Approved"
    }
# ==========================================================
# SECTION 7: REJECT LEAVE APPLICATION
# ==========================================================

# Allow an authorized HR administrator to reject
# a pending employee leave application.

@router.put("/reject/{leave_id}")
def reject_leave(
    leave_id: str,
    request: LeaveApprovalRequest
):

    with engine.begin() as connection:

        # Verify that the approver exists.
        approver = connection.execute(
            text("""
                SELECT employee_id
                FROM employees
                WHERE employee_id = :approver_id
            """),
            {
                "approver_id": request.approver_employee_id
            }
        ).first()

        if not approver:
            raise HTTPException(
                status_code=404,
                detail="Approver employee not found"
            )

        # Update the application status to Rejected.
        result = connection.execute(
            text("""
                UPDATE leave_requests
                SET
                    approval_status = 'Rejected',
                    approver_employee_id = :approver_id
                WHERE
                    leave_id = :leave_id
                    AND approval_status = 'Pending'
            """),
            {
                "leave_id": leave_id,
                "approver_id": request.approver_employee_id
            }
        )

        # Check whether the application was updated.
        if result.rowcount == 0:

            existing = connection.execute(
                text("""
                    SELECT leave_id
                    FROM leave_requests
                    WHERE leave_id = :leave_id
                """),
                {"leave_id": leave_id}
            ).first()

            if not existing:
                raise HTTPException(
                    status_code=404,
                    detail="Leave application not found"
                )

            raise HTTPException(
                status_code=409,
                detail="Leave application is not pending"
            )

    # Return rejection confirmation.
    return {
        "message": "Leave application rejected successfully",
        "leave_id": leave_id,
        "approver_employee_id": request.approver_employee_id,
        "status": "Rejected"
    }