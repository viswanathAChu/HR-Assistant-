# ==========================================================
# BANK HR ASSISTANT - LEAVE ENTITLEMENT SERVICE
# ==========================================================

# Import required libraries
from datetime import date
from sqlalchemy import text

# Import MySQL database engine
from app.database.connection import engine


# ==========================================================
# SECTION 1: GET EMPLOYEE DETAILS
# ==========================================================

# Retrieve employee information from the database.
# Employment type will help identify applicable leave rules.

def get_employee_details(employee_id: str):

    query = text("""
        SELECT
            employee_id,
            first_name,
            last_name,
            employment_type,
            employment_status
        FROM employees
        WHERE employee_id = :employee_id
    """)

    with engine.connect() as connection:

        employee = connection.execute(
            query,
            {"employee_id": employee_id}
        ).mappings().first()

    if not employee:
        return None

    return dict(employee)


# ==========================================================
# SECTION 2: GET LEAVE ENTITLEMENT RULES
# ==========================================================

# Retrieve the applicable entitlement rule for an employee.
#
# Exact employee-group rules take priority over ALL rules.
# Only verified policy rules with configured entitlement
# values will be used to calculate remaining balances.

def get_leave_entitlement(leave_type: str, employee_group: str):

    query = text("""
        SELECT
            leave_type,
            employee_group,
            annual_entitlement_days,
            carry_forward_limit,
            carry_forward_allowed,
            policy_source_status,
            rule_description

        FROM leave_entitlements

        WHERE leave_type = :leave_type
          AND employee_group IN ('ALL', :employee_group)
          AND is_active = TRUE
          AND (effective_from IS NULL OR effective_from <= :today)
          AND (effective_to IS NULL OR effective_to >= :today)

        ORDER BY
            CASE
                WHEN employee_group = :employee_group THEN 1
                ELSE 2
            END

        LIMIT 1
    """)

    with engine.connect() as connection:

        entitlement = connection.execute(
            query,
            {
                "leave_type": leave_type,
                "employee_group": employee_group,
                "today": date.today()
            }
        ).mappings().first()

    if not entitlement:
        return None

    return dict(entitlement)


# ==========================================================
# SECTION 3: CALCULATE APPROVED AND PENDING LEAVE
# ==========================================================

# Calculate how many leave days an employee has already used
# and how many days are waiting for approval.

def get_leave_usage(employee_id: str, leave_type: str, year: int):

    query = text("""
        SELECT

            COALESCE(
                SUM(
                    CASE
                        WHEN approval_status = 'Approved'
                        THEN days_requested
                        ELSE 0
                    END
                ), 0
            ) AS approved_leave,

            COALESCE(
                SUM(
                    CASE
                        WHEN approval_status = 'Pending'
                        THEN days_requested
                        ELSE 0
                    END
                ), 0
            ) AS pending_leave

        FROM leave_requests

        WHERE employee_id = :employee_id
          AND leave_type = :leave_type
          AND YEAR(start_date) = :year
    """)

    with engine.connect() as connection:

        result = connection.execute(
            query,
            {
                "employee_id": employee_id,
                "leave_type": leave_type,
                "year": year
            }
        ).mappings().first()

    return dict(result)


# ==========================================================
# SECTION 4: CALCULATE REMAINING LEAVE BALANCE
# ==========================================================

# Remaining balance =
# Annual entitlement - Approved leave used
#
# Pending leave is displayed separately and is not deducted
# until the application receives approval.

def calculate_remaining_balance(
    annual_entitlement,
    approved_leave
):

    # Do not calculate if official entitlement is unavailable.
    if annual_entitlement is None:
        return None

    remaining = float(annual_entitlement) - float(approved_leave)

    return round(remaining, 2)


# ==========================================================
# SECTION 5: GENERATE EMPLOYEE LEAVE SUMMARY
# ==========================================================

# Main service function.
# Combines employee information, entitlement rules,
# approved leave and pending leave into one summary.

def generate_leave_summary(employee_id: str, year: int = None):

    # Use the current calendar year if no year is provided.
    if year is None:
        year = date.today().year

    # Step 1: Retrieve employee details.
    employee = get_employee_details(employee_id)

    if not employee:
        return None

    # Step 2: Identify employee group.
    employee_group = employee.get("employment_type") or "ALL"

    # Step 3: Retrieve all leave types configured in the system.
    query = text("""
        SELECT DISTINCT leave_type
        FROM leave_entitlements
        WHERE is_active = TRUE
    """)

    with engine.connect() as connection:

        leave_types = connection.execute(query).scalars().all()

    # Also include leave types already present in employee history.
    history_query = text("""
        SELECT DISTINCT leave_type
        FROM leave_requests
        WHERE employee_id = :employee_id
    """)

    with engine.connect() as connection:

        historical_types = connection.execute(
            history_query,
            {"employee_id": employee_id}
        ).scalars().all()

    # Combine configured and historical leave types.
    leave_types = sorted(set(leave_types) | set(historical_types))

    leave_summary = []

    # Step 4: Calculate each leave type separately.
    for leave_type in leave_types:

        # Retrieve applicable entitlement.
        entitlement = get_leave_entitlement(
            leave_type,
            employee_group
        )

        # Retrieve approved and pending leave usage.
        usage = get_leave_usage(
            employee_id,
            leave_type,
            year
        )

        # Extract entitlement value.
        annual_entitlement = (
            entitlement.get("annual_entitlement_days")
            if entitlement else None
        )

        # Verify whether the entitlement comes from an
        # approved/verified policy source.
        policy_verified = (
            entitlement is not None
            and entitlement.get("policy_source_status") == "VERIFIED"
            and annual_entitlement is not None
        )

        # Calculate remaining balance only for verified rules.
        remaining_balance = None

        if policy_verified:

            remaining_balance = calculate_remaining_balance(
                annual_entitlement,
                usage["approved_leave"]
            )

        # Prepare the leave summary.
        leave_summary.append({

            "leave_type": leave_type,

            "annual_entitlement": (
                float(annual_entitlement)
                if annual_entitlement is not None
                else None
            ),

            "approved_leave": float(
                usage["approved_leave"]
            ),

            "pending_leave": float(
                usage["pending_leave"]
            ),

            "remaining_balance": remaining_balance,

            "entitlement_verified": policy_verified,

            "policy_source_status": (
                entitlement.get("policy_source_status")
                if entitlement else "NOT_CONFIGURED"
            )
        })

    # Step 5: Return the complete employee leave summary.
    return {

        "employee_id": employee_id,

        "employee_name": (
            employee["first_name"]
            + " "
            + (employee["last_name"] or "")
        ).strip(),

        "employment_type": employee_group,

        "year": year,

        "leave_summary": leave_summary

    }