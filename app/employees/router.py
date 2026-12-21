
from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.employees.service import get_employee_by_id

router = APIRouter(
    prefix="/employees",
    tags=["Employees"]
)


@router.get("/{employee_id}")
def get_employee(employee_id: str):

    try:
        employee = get_employee_by_id(employee_id)

        if employee is None:
            raise HTTPException(
                status_code=404,
                detail="Employee not found"
            )

        return {
            "success": True,
            "data": employee
        }

    except HTTPException:
        raise

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve employee information"
        )
