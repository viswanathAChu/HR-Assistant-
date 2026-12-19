
from datetime import date, datetime
from decimal import Decimal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.config import APP_NAME, APP_VERSION
from app.agent.service import generate_response
from app.database import (
    get_employee,
    get_employee_records,
    database_health,
    create_leave_request,
    get_hr_employee,
    get_pending_leave_requests,
    update_leave_status,
)


app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description="AI-powered HR Assistant API",
)


class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None


class LeaveApplicationRequest(BaseModel):
    employee_id: str = Field(min_length=1, max_length=50)
    leave_type: str
    start_date: date
    end_date: date


def make_json_safe(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()

    if isinstance(value, Decimal):
        return float(value)

    return value


def safe_records(rows):
    return [
        {
            key: make_json_safe(value)
            for key, value in row.items()
        }
        for row in rows
    ]


@app.get("/")
def home():
    return {
        "message": "Welcome to HR Assistant",
        "status": "Running",
    }


@app.get("/health")
def health_check():
    return {"status": "online"}


@app.post("/chat")
def chat(request: ChatRequest):
    response, conversation_id = generate_response(
        request.message,
        conversation_id=request.conversation_id,
    )

    return {
        "user_message": request.message,
        "response": response,
        "conversation_id": conversation_id,
    }


# ----------------------------------
# Azure SQL Database endpoints
# ----------------------------------

@app.get("/database-health")
def check_database():
    try:
        result = database_health()
        return {
            "status": "connected",
            "database": result["database_name"],
        }
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Database connection failed",
        )


@app.get("/employees/{employee_id}")
def employee_details(employee_id: str):
    try:
        employee = get_employee(employee_id)

        if not employee:
            raise HTTPException(
                status_code=404,
                detail="Employee not found",
            )

        return {
            "success": True,
            "data": safe_records([employee])[0],
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve employee details",
        )


@app.get("/employees/{employee_id}/leave")
def employee_leave(employee_id: str):
    try:
        employee = get_employee(employee_id)

        if not employee:
            raise HTTPException(
                status_code=404,
                detail="Employee not found",
            )

        records = get_employee_records(
            "leave_records",
            employee_id,
        )

        return {
            "success": True,
            "employee_id": employee_id,
            "data": safe_records(records),
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve leave records",
        )


@app.get("/employees/{employee_id}/attendance")
def employee_attendance(employee_id: str):
    try:
        employee = get_employee(employee_id)

        if not employee:
            raise HTTPException(
                status_code=404,
                detail="Employee not found",
            )

        records = get_employee_records(
            "attendance",
            employee_id,
        )

        return {
            "success": True,
            "employee_id": employee_id,
            "data": safe_records(records),
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve attendance records",
        )


@app.get("/employees/{employee_id}/payroll")
def employee_payroll(employee_id: str):
    try:
        employee = get_employee(employee_id)

        if not employee:
            raise HTTPException(
                status_code=404,
                detail="Employee not found",
            )

        records = get_employee_records(
            "payroll",
            employee_id,
        )

        return {
            "success": True,
            "employee_id": employee_id,
            "data": safe_records(records),
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve payroll records",
        )


# ----------------------------------
# Leave application endpoint
# ----------------------------------

@app.post("/leave/apply", status_code=201)
def apply_for_leave(request: LeaveApplicationRequest):
    try:
        result = create_leave_request(
            employee_id=request.employee_id,
            leave_type=request.leave_type,
            start_date=request.start_date,
            end_date=request.end_date,
        )

        return {
            "success": True,
            "message": "Leave application submitted successfully",
            "data": result,
        }

    except LookupError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to submit leave application",
        )

class LeaveDecisionRequest(BaseModel):
    approver_employee_id: str
    decision: str


@app.get("/hr/{employee_id}")
def check_hr_employee(employee_id: str):
    try:
        employee = get_hr_employee(employee_id)

        if not employee:
            raise HTTPException(
                status_code=403,
                detail="Employee is not an active HR Manager or HR Executive"
            )

        return {
            "message": "HR employee verified",
            "employee": make_json_safe(employee)
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/hr/leave/pending")
def view_pending_leave_requests():
    try:
        requests = get_pending_leave_requests()

        return {
            "total_pending": len(requests),
            "requests": safe_records(requests)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/hr/leave/{leave_id}/decision")
def decide_leave_request(
    leave_id: str,
    request: LeaveDecisionRequest,
):
    try:
        decision = request.decision.strip().capitalize()

        if decision not in {"Approved", "Rejected"}:
            raise HTTPException(
                status_code=400,
                detail="Decision must be Approved or Rejected"
            )

        result = update_leave_status(
            leave_id=leave_id,
            approver_employee_id=request.approver_employee_id,
            new_status=decision,
        )

        return {
            "message": f"Leave request {decision.lower()} successfully",
            "result": result
        }

    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))

    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

