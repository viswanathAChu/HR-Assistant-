from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field, EmailStr

from app.config import APP_NAME, APP_VERSION
from app.agent.service import generate_response
from app.database import (
    get_employee, get_employee_records, database_health, create_leave_request,
    get_pending_leave_requests, get_pending_leave_count, get_active_employee_count,
    update_leave_status,
    create_user_account, create_employee_record, update_employee_record,
    get_current_published_agreement, user_accepted_agreement,
    accept_user_agreement, publish_user_agreement,
)
from app.security import (
    authenticate_user, create_access_token, get_current_user, require_roles,
    hash_password, update_user_password,
)

app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description="AI-powered HR Assistant API",
)


class LoginRequest(BaseModel):
    employee_id: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=12, max_length=200)


class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None


class LeaveApplicationRequest(BaseModel):
    leave_type: str
    start_date: date
    end_date: date


class EmployeeCreateRequest(BaseModel):
    employee_id: str = Field(min_length=2, max_length=100)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: Optional[str] = Field(default=None, max_length=100)
    work_email: EmailStr
    department_id: Optional[int] = None
    designation: str
    manager_employee_id: Optional[str] = None
    location_city: Optional[str] = None
    location_state: Optional[str] = None
    country: Optional[str] = None
    employment_type: Optional[str] = None
    joining_date: str
    employment_status: str = "Active"
    temporary_password: str = Field(min_length=12, max_length=200)
    role: str = "EMPLOYEE"


class EmployeeUpdateRequest(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    work_email: Optional[EmailStr] = None
    department_id: Optional[int] = None
    designation: Optional[str] = None
    manager_employee_id: Optional[str] = None
    location_city: Optional[str] = None
    location_state: Optional[str] = None
    country: Optional[str] = None
    employment_type: Optional[str] = None
    joining_date: Optional[str] = None
    employment_status: Optional[str] = None


class LeaveDecisionRequest(BaseModel):
    decision: str


class AgreementAcceptRequest(BaseModel):
    agreement_id: int


class AgreementPublishRequest(BaseModel):
    version: str
    title: str
    content: str


def make_json_safe(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    return value


def safe_records(rows):
    return [{key: make_json_safe(value) for key, value in row.items()} for row in rows]


@app.get("/")
def home():
    return {"message": "Welcome to HR Assistant", "status": "Running"}


@app.get("/health")
def health_check():
    return {"status": "online"}


@app.post("/auth/login")
def login(request: LoginRequest):
    user = authenticate_user(request.employee_id, request.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid employee ID or password.")
    token = create_access_token(user)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {k: user[k] for k in ("employee_id", "full_name", "email", "role")} | {"must_change_password": bool(user.get("must_change_password", False))},
    }


@app.get("/auth/me")
def who_am_i(user=Depends(get_current_user)):
    return {
        "employee_id": user["employee_id"],
        "full_name": user["full_name"],
        "email": user["email"],
        "role": user["role"],
        "must_change_password": bool(user.get("must_change_password", False)),
    }


@app.post("/auth/change-password")
def change_password(request: ChangePasswordRequest, user=Depends(get_current_user)):
    try:
        update_user_password(user["user_id"], request.current_password, request.new_password)
        return {"success": True, "message": "Password updated successfully. Please sign in again."}
    except PermissionError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.get("/database-health")
def database_health_check(user=Depends(require_roles("EMPLOYEE", "HR_EXECUTIVE", "HR_ADMIN"))):
    try:
        return database_health()
    except Exception:
        raise HTTPException(status_code=500, detail="Database health check failed.")


def answer_dataset_question(message: str, user: dict):
    """Answer supported live-data questions from Azure SQL; return None for policy/general questions."""
    question = message.lower().strip()
    role = user.get("role", "EMPLOYEE").upper()
    is_hr = role in {"HR_EXECUTIVE", "HR_ADMIN"}
    employee_id = user["employee_id"]

    # HR-wide pending leave questions must use the live leave table.
    leave_words = any(word in question for word in ("leave", "leaves", "time off"))
    pending_words = any(word in question for word in ("pending", "awaiting", "not approved", "approval"))
    count_words = any(word in question for word in ("how many", "count", "number of", "total"))
    list_words = any(word in question for word in ("show", "list", "display", "which", "details"))

    if is_hr and leave_words and pending_words:
        if count_words and not list_words:
            count = get_pending_leave_count()
            return f"There are {count} leave application(s) currently pending approval."

        pending_requests = get_pending_leave_requests()
        if not pending_requests:
            return "There are currently no pending leave applications."

        lines = [f"There are {len(pending_requests)} leave application(s) pending approval:"]
        for record in pending_requests:
            lines.append(
                "- " + ", ".join(
                    f"{key}: {make_json_safe(value)}"
                    for key, value in record.items()
                    if key in {
                        "leave_id", "employee_id", "leave_type", "start_date",
                        "end_date", "days_requested", "request_date", "approval_status"
                    }
                )
            )
        return "\n".join(lines)

    # HR-only aggregate employee count.
    if is_hr and any(term in question for term in ("employee count", "number of employees", "how many employees", "total employees", "active employees")):
        count = get_active_employee_count()
        return f"There are currently {count} active employee(s) in the database."

    # Personal employee records are always scoped to the authenticated user's ID.
    if any(term in question for term in ("my leave", "my leaves", "leave history", "leave request", "leave requests", "my attendance", "attendance record", "attendance records", "my payroll", "my salary", "salary details", "payroll details")):
        if any(term in question for term in ("attendance",)):
            table_name = "attendance"
            label = "attendance"
        elif any(term in question for term in ("payroll", "salary")):
            table_name = "payroll"
            label = "payroll"
        else:
            table_name = "leave_records"
            label = "leave"

        records = get_employee_records(table_name, employee_id)
        if not records:
            return f"I couldn't find any {label} records for your employee account."

        if table_name == "leave_records" and pending_words:
            records = [
                row for row in records
                if str(row.get("approval_status", "")).lower() == "pending"
            ]
            if not records:
                return "You currently have no pending leave applications."
            heading = f"You have {len(records)} pending leave application(s):"
        else:
            heading = f"Here are your {label} records ({len(records)}):"

        lines = [heading]
        for record in records[:20]:
            details = ", ".join(
                f"{key}: {make_json_safe(value)}" for key, value in record.items()
            )
            lines.append(f"- {details}")
        if len(records) > 20:
            lines.append(f"Showing the first 20 of {len(records)} records.")
        return "\n".join(lines)

    # Personal employee profile questions.
    if any(term in question for term in ("my employee details", "my profile", "my designation", "my department", "my joining date")):
        employee = get_employee(employee_id)
        if not employee:
            return "I couldn't find your employee profile in the database."
        details = ", ".join(
            f"{key}: {make_json_safe(value)}" for key, value in employee.items()
        )
        return f"Here are your employee details: {details}"

    return None


@app.post("/chat")
def chat(request: ChatRequest, user=Depends(require_roles("EMPLOYEE", "HR_EXECUTIVE", "HR_ADMIN"))):
    # First check whether the question needs live employee/HR data from Azure SQL.
    # Policy and general questions continue to use the existing Foundry agent unchanged.
    try:
        dataset_response = answer_dataset_question(request.message, user)
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to retrieve the requested information from the HR database: {error}",
        ) from error

    if dataset_response is not None:
        return {
            "user_message": request.message,
            "response": dataset_response,
            "conversation_id": request.conversation_id,
        }

    response, conversation_id = generate_response(
        request.message,
        conversation_id=request.conversation_id,
    )
    return {
        "user_message": request.message,
        "response": response,
        "conversation_id": conversation_id,
    }


@app.get("/employees/me")
def my_employee_details(user=Depends(require_roles("EMPLOYEE", "HR_EXECUTIVE", "HR_ADMIN"))):
    employee = get_employee(user["employee_id"])
    if not employee:
        raise HTTPException(status_code=404, detail="Employee record not found.")
    return {"success": True, "data": safe_records([employee])[0]}


@app.get("/employees/me/{record_type}")
def my_employee_records(record_type: str, user=Depends(require_roles("EMPLOYEE", "HR_EXECUTIVE", "HR_ADMIN"))):
    table_map = {"leave": "leave_records", "attendance": "attendance", "payroll": "payroll"}
    if record_type not in table_map:
        raise HTTPException(status_code=404, detail="Unknown record type.")
    records = get_employee_records(table_map[record_type], user["employee_id"])
    return {"employee_id": user["employee_id"], "data": safe_records(records)}


@app.post("/leave/apply", status_code=201)
def apply_for_leave(request: LeaveApplicationRequest, user=Depends(require_roles("EMPLOYEE"))):
    try:
        result = create_leave_request(
            employee_id=user["employee_id"],
            leave_type=request.leave_type,
            start_date=request.start_date,
            end_date=request.end_date,
        )
        return {"success": True, "message": "Leave application submitted.", "data": result}
    except (LookupError, ValueError) as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.get("/hr/employees/{employee_id}")
def hr_get_employee(employee_id: str, user=Depends(require_roles("HR_EXECUTIVE", "HR_ADMIN"))):
    employee = get_employee(employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found.")
    return {"success": True, "data": safe_records([employee])[0]}


@app.post("/hr/employees", status_code=201)
def hr_create_employee(request: EmployeeCreateRequest, user=Depends(require_roles("HR_ADMIN"))):
    if request.role not in {"EMPLOYEE", "HR_EXECUTIVE"}:
        raise HTTPException(status_code=400, detail="HR Admin accounts must be provisioned separately.")
    data = request.model_dump(exclude={"temporary_password", "role"})
    data["work_email"] = str(request.work_email)
    try:
        create_employee_record(data)
        full_name = f"{request.first_name} {request.last_name or ''}".strip()
        create_user_account(
            request.employee_id, full_name, str(request.work_email),
            hash_password(request.temporary_password), request.role
        )
        # New employee accounts must replace the HR-issued temporary password at first login.
        from app.database import get_engine
        from sqlalchemy import text
        with get_engine().begin() as conn:
            conn.execute(text("UPDATE dbo.users SET must_change_password = 1 WHERE employee_id = :employee_id"), {"employee_id": request.employee_id})
        return {"success": True, "message": "Employee and login account created.", "employee_id": request.employee_id}
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))


@app.put("/hr/employees/{employee_id}")
def hr_update_employee(employee_id: str, request: EmployeeUpdateRequest, user=Depends(require_roles("HR_ADMIN"))):
    data = request.model_dump(exclude_unset=True)
    if "work_email" in data and data["work_email"] is not None:
        data["work_email"] = str(data["work_email"])
    try:
        update_employee_record(employee_id, data)
        return {"success": True, "message": "Employee record updated in Azure SQL."}
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error))


@app.get("/hr/leave/pending")
def view_pending_leave_requests(user=Depends(require_roles("HR_EXECUTIVE", "HR_ADMIN"))):
    requests = get_pending_leave_requests()
    return {"total_pending": len(requests), "requests": safe_records(requests)}


@app.put("/hr/leave/{leave_id}/decision")
def decide_leave_request(leave_id: str, request: LeaveDecisionRequest, user=Depends(require_roles("HR_ADMIN"))):
    decision = request.decision.strip().capitalize()
    if decision not in {"Approved", "Rejected"}:
        raise HTTPException(status_code=400, detail="Decision must be Approved or Rejected.")
    try:
        result = update_leave_status(
            leave_id=leave_id,
            approver_employee_id=user["employee_id"],
            new_status=decision,
        )
        return {"message": f"Leave request {decision.lower()} successfully", "result": result}
    except (PermissionError, LookupError, ValueError) as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.get("/agreements/current")
def current_agreement(user=Depends(get_current_user)):
    agreement = get_current_published_agreement()
    if not agreement:
        return {"required": False, "agreement": None, "accepted": True}
    accepted = user_accepted_agreement(user["user_id"], agreement["agreement_id"])
    return {"required": True, "accepted": accepted, "agreement": agreement}


@app.post("/agreements/accept")
def accept_agreement(request: AgreementAcceptRequest, user=Depends(get_current_user)):
    current = get_current_published_agreement()
    if not current or current["agreement_id"] != request.agreement_id:
        raise HTTPException(status_code=409, detail="This agreement is no longer current.")
    accept_user_agreement(user["user_id"], request.agreement_id)
    return {"success": True, "message": "Agreement accepted."}


@app.post("/hr/agreements/publish")
def publish_agreement(request: AgreementPublishRequest, user=Depends(require_roles("HR_ADMIN"))):
    if not request.content.strip():
        raise HTTPException(status_code=400, detail="Agreement content cannot be empty.")
    try:
        publish_user_agreement(user["user_id"], request.version, request.title, request.content)
        return {"success": True, "message": "New agreement published. Users must accept it at next login."}
    except Exception:
        raise HTTPException(status_code=409, detail="Unable to publish agreement. Check that the version is unique.")
