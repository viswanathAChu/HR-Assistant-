import requests
import streamlit as st
from datetime import date
import os

BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
st.set_page_config(page_title="HR Assistant Portal", page_icon="🏦", layout="wide")

st.markdown("""
<style>
/* ---------- Global enterprise theme ---------- */
:root {
    --navy: #10243a;
    --navy-2: #173653;
    --blue: #1769aa;
    --blue-hover: #12558b;
    --ink: #17212b;
    --muted: #526273;
    --line: #dce4ec;
    --surface: #ffffff;
    --page: #f3f6fa;
}
.stApp {
    background: var(--page);
    color: var(--ink);
}
html, body, [class*="css"] {
    color: var(--ink);
}
[data-testid="stAppViewContainer"] .main .block-container {
    max-width: 1440px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}
h1, h2, h3, h4, p, label, .stMarkdown, [data-testid="stCaptionContainer"] {
    color: var(--ink);
}
[data-testid="stCaptionContainer"] p {
    color: var(--muted) !important;
}

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] {
    background: var(--navy) !important;
    border-right: 1px solid #203b56;
}
section[data-testid="stSidebar"] > div {
    background: var(--navy) !important;
}
section[data-testid="stSidebar"] * {
    color: #f4f7fb !important;
}
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #d7e2ee !important;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label {
    background: transparent;
    border-radius: 9px;
    padding: 7px 10px;
    margin: 2px 0;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: #203d59;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label p {
    color: #f4f7fb !important;
    font-weight: 500;
}
section[data-testid="stSidebar"] hr {
    border-color: #36506a;
}

/* ---------- Hero and cards ---------- */
.hero {
    padding: 30px 34px;
    border-radius: 18px;
    background: linear-gradient(120deg, #ffffff 0%, #eaf2f9 100%);
    border: 1px solid var(--line);
    box-shadow: 0 5px 18px rgba(16, 36, 58, .05);
    margin-bottom: 25px;
}
.hero h1 {
    color: var(--navy) !important;
    margin: 0 0 8px 0;
    font-size: 2.25rem;
    font-weight: 750;
    letter-spacing: -.5px;
}
.hero p {
    color: #435568 !important;
    margin-bottom: 0;
    font-size: 1.05rem;
}
.muted { color: var(--muted) !important; }

/* ---------- Inputs ---------- */
.stTextInput label, .stTextArea label, .stSelectbox label,
.stNumberInput label, .stDateInput label {
    color: var(--ink) !important;
    font-weight: 600;
}
.stTextInput input, .stTextArea textarea, .stNumberInput input,
.stSelectbox [data-baseweb="select"] > div,
.stDateInput input {
    color: #111827 !important;
    background: #ffffff !important;
    border: 1px solid #cbd5df !important;
    border-radius: 9px !important;
}
.stTextInput input::placeholder, .stTextArea textarea::placeholder {
    color: #687789 !important;
}

/* ---------- Buttons ---------- */
.stButton > button, .stFormSubmitButton > button {
    background: var(--blue);
    color: #ffffff !important;
    border: 1px solid var(--blue);
    border-radius: 9px;
    min-height: 42px;
    font-weight: 650;
    transition: background .15s ease, transform .15s ease;
}
.stButton > button:hover, .stFormSubmitButton > button:hover {
    background: var(--blue-hover);
    border-color: var(--blue-hover);
    color: #ffffff !important;
}
section[data-testid="stSidebar"] .stButton > button {
    background: #ffffff;
    color: var(--navy) !important;
    border-color: #ffffff;
}
section[data-testid="stSidebar"] .stButton > button:hover {
    background: #e8eef5;
    color: var(--navy) !important;
}

/* ---------- Chat ---------- */
[data-testid="stChatMessage"] {
    background: #ffffff;
    border: 1px solid var(--line);
    border-radius: 14px;
    padding: 14px 16px;
    box-shadow: 0 2px 8px rgba(16, 36, 58, .035);
}
[data-testid="stChatMessage"] p,
[data-testid="stChatMessage"] li {
    color: #17212b !important;
}
[data-testid="stChatInput"] {
    border: 1px solid #cbd5df;
    border-radius: 12px;
    background: #ffffff;
}
[data-testid="stChatInput"] textarea {
    color: #111827 !important;
}

/* ---------- Data and forms ---------- */
[data-testid="stDataFrame"], [data-testid="stTable"] {
    border: 1px solid var(--line);
    border-radius: 10px;
    overflow: hidden;
}
[data-testid="stForm"] {
    background: #ffffff;
    border: 1px solid var(--line);
    border-radius: 14px;
    padding: 18px;
}
div[data-testid="stAlert"] {
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)

def api(method, path, token=None, **kwargs):
    headers = kwargs.pop("headers", {})
    if token:
        headers["Authorization"] = f"Bearer {token}"
    response = requests.request(method, f"{BASE_URL}{path}", headers=headers, timeout=45, **kwargs)
    if response.status_code >= 400:
        try: detail = response.json().get("detail", response.text)
        except Exception: detail = response.text
        raise RuntimeError(f"{response.status_code}: {detail}")
    return response.json() if response.content else {}

if "token" not in st.session_state: st.session_state.token = None
if "user" not in st.session_state: st.session_state.user = None
if "conversation_id" not in st.session_state: st.session_state.conversation_id = None
if "messages" not in st.session_state: st.session_state.messages = []

def logout():
    st.session_state.token = None
    st.session_state.user = None
    st.session_state.messages = []
    st.session_state.conversation_id = None
    st.rerun()

if not st.session_state.token:
    st.markdown('<div class="hero"><h1>HR Assistant</h1><p class="muted">Secure employee and HR services portal</p></div>', unsafe_allow_html=True)
    with st.form("login_form"):
        st.subheader("Sign in")
        employee_id = st.text_input("Employee ID", placeholder="e.g. EMP0003")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login", type="primary", use_container_width=True)
    if submitted:
        try:
            result = api("POST", "/auth/login", json={"employee_id":employee_id,"password":password})
            st.session_state.token = result["access_token"]
            st.session_state.user = result["user"]
            st.rerun()
        except Exception as e:
            st.error(str(e))
    st.stop()

token = st.session_state.token
try:
    user = api("GET", "/auth/me", token)
    st.session_state.user = user
except Exception:
    st.error("Your session has expired. Please log in again.")
    logout()

user = st.session_state.user
role = user["role"]

# First-login password setup: temporary passwords cannot be used to enter the portal.
if user.get("must_change_password", False):
    st.title("Set Your Personal Password")
    st.info("Your HR team issued a temporary password. Create your own password to continue.")
    with st.form("first_login_password_form"):
        current_pw = st.text_input("Temporary password", type="password")
        new_pw = st.text_input("New password (minimum 12 characters)", type="password")
        confirm_pw = st.text_input("Confirm new password", type="password")
        change_now = st.form_submit_button("Set password", type="primary")
    if change_now:
        if new_pw != confirm_pw:
            st.error("The new passwords do not match.")
        elif len(new_pw) < 12:
            st.error("Your new password must contain at least 12 characters.")
        else:
            try:
                api("POST", "/auth/change-password", st.session_state.token, json={"current_password": current_pw, "new_password": new_pw})
                st.success("Password changed. Please log in with your new password.")
                st.session_state.token = None
                st.session_state.user = None
                st.rerun()
            except Exception as e:
                st.error(str(e))
    st.stop()
is_hr = role in ("HR_ADMIN", "HR_EXECUTIVE")
if not is_hr and role != "EMPLOYEE":
    st.error("Your account role is not recognized.")
    logout()

# Agreement gate before showing any portal page.
try:
    agreement_state = api("GET", "/agreements/current", token)
except Exception as e:
    st.error(f"Unable to check User Agreement: {e}")
    st.stop()

if agreement_state.get("required") and not agreement_state.get("accepted"):
    agreement = agreement_state["agreement"]
    st.title("User Agreement")
    st.caption(f"Version {agreement['version']}")
    st.text_area("Please read the agreement", agreement["content"], height=320, disabled=True)
    if st.checkbox("I have read and agree to the User Agreement", key="agreement_confirm"):
        if st.button("Accept and continue", type="primary"):
            try:
                api("POST", "/agreements/accept", token, json={"agreement_id":agreement["agreement_id"]})
                st.rerun()
            except Exception as e: st.error(str(e))
    st.stop()

with st.sidebar:
    st.markdown("## 🏦 HR Assistant")
    st.write(f"**{user['full_name']}**")
    st.caption(f"{user['employee_id']} · {role.replace('_',' ').title()}")
    st.divider()
    items = ["New Chat", "My Profile", "Account Security", "Leave Applications", "Attendance Records", "Payroll & Salary", "Salary Hike Requests", "HR Policies & Guidelines"]
    if is_hr:
        items = ["New Chat", "Employee Management", "Employee Information", "Pending Leave Applications", "Leave Approvals", "Attendance Management", "Payroll Management", "Account Security", "Salary Hike Requests", "HR Policies & Guidelines"]
        if role == "HR_ADMIN": items += ["User Agreement Management"]
    page = st.radio("Navigation", items, label_visibility="collapsed")
    st.divider()
    if st.button("Log out", use_container_width=True): logout()

st.markdown(f'<div class="hero"><h1>{"HR Management Portal" if is_hr else "Employee Self-Service Portal"}</h1><p class="muted">Welcome, {user["full_name"]}. Your access is restricted to your assigned role.</p></div>', unsafe_allow_html=True)

if page == "Account Security":
    st.subheader("Change Password")
    st.caption("Use a unique password that is at least 12 characters long.")
    with st.form("change_password_form"):
        current_pw = st.text_input("Current password", type="password")
        new_pw = st.text_input("New password", type="password")
        confirm_pw = st.text_input("Confirm new password", type="password")
        submitted = st.form_submit_button("Update password", type="primary")
    if submitted:
        if new_pw != confirm_pw:
            st.error("The new passwords do not match.")
        elif len(new_pw) < 12:
            st.error("New password must contain at least 12 characters.")
        else:
            try:
                api("POST", "/auth/change-password", token, json={"current_password": current_pw, "new_password": new_pw})
                st.success("Password changed. Please log in again.")
                logout()
            except Exception as e:
                st.error(str(e))

elif page == "New Chat":
    st.subheader("🤖 HR Assistant Chatbot")
    st.caption("Ask questions about HR policies, leave, attendance, payroll and workplace guidelines.")
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]): st.markdown(msg["content"])
    prompt = st.chat_input("Ask your HR Assistant...")
    if prompt:
        st.session_state.messages.append({"role":"user","content":prompt})
        with st.chat_message("user"): st.markdown(prompt)
        try:
            result = api("POST", "/chat", token, json={"message":prompt,"conversation_id":st.session_state.conversation_id})
            st.session_state.conversation_id = result.get("conversation_id")
            answer = result["response"]
        except Exception as e: answer = f"Unable to get a response: {e}"
        st.session_state.messages.append({"role":"assistant","content":answer})
        with st.chat_message("assistant"): st.markdown(answer)

elif page in ("My Profile",):
    data = api("GET", "/employees/me", token)["data"]
    st.subheader("My Employee Profile")
    st.json(data)

elif page == "Leave Applications":
    st.subheader("Apply for Leave")
    st.caption(
        "Submit a leave request. Your HR team will review it and update its status."
    )

    with st.form("employee_leave_application_form", clear_on_submit=True):
        leave_type = st.selectbox(
            "Leave Type",
            ["Casual Leave", "Earned Leave", "Sick Leave", "Unpaid Leave"],
        )
        col1, col2 = st.columns(2)
        start_date = col1.date_input("Start Date", min_value=date.today())
        end_date = col2.date_input("End Date", min_value=date.today())
        submitted = st.form_submit_button(
            "Submit Leave Request", type="primary"
        )

    if submitted:
        if end_date < start_date:
            st.error("End date cannot be earlier than start date.")
        else:
            try:
                result = api(
                    "POST",
                    "/leave/apply",
                    token,
                    json={
                        "leave_type": leave_type,
                        "start_date": start_date.isoformat(),
                        "end_date": end_date.isoformat(),
                    },
                )
                st.success(result.get("message", "Leave request submitted successfully."))
                if result.get("data"):
                    st.write("Your request details:")
                    st.json(result["data"])
            except Exception as e:
                st.error(f"Unable to submit leave request: {e}")

    st.divider()
    st.subheader("My Leave History")
    try:
        leave_data = api("GET", "/employees/me/leave", token)["data"]
        if leave_data:
            st.dataframe(leave_data, use_container_width=True, hide_index=True)
        else:
            st.info("You have not submitted any leave applications yet.")
    except Exception as e:
        st.error(f"Unable to load your leave history: {e}")

elif page in ("Attendance Records", "Payroll & Salary Details", "Payroll & Salary"):
    kind = {
        "Attendance Records": "attendance",
        "Payroll & Salary Details": "payroll",
        "Payroll & Salary": "payroll",
    }[page]
    data = api("GET", f"/employees/me/{kind}", token)["data"]
    st.subheader(page)
    st.dataframe(data, use_container_width=True)

elif page == "Employee Management":
    st.subheader("Add New Employee")
    with st.form("add_employee"):
        c1,c2 = st.columns(2)
        eid = c1.text_input("Employee ID")
        first = c2.text_input("First name")
        last = c1.text_input("Last name")
        email = c2.text_input("Official email")
        dept = c1.number_input("Department ID", min_value=1, step=1)
        designation = c2.text_input("Designation")
        manager = c1.text_input("Reporting manager employee ID")
        city = c2.text_input("City")
        state = c1.text_input("State")
        country = c2.text_input("Country", value="India")
        emp_type = c1.selectbox("Employment type", ["Permanent","Contract","Intern"])
        joining = c2.date_input("Joining date", value=date.today())
        account_role = st.selectbox("Account role", ["EMPLOYEE","HR_EXECUTIVE"])
        temp_pw = st.text_input("Temporary password (minimum 12 characters)", type="password")
        save = st.form_submit_button("Create employee and login", type="primary")
    if save:
        payload = {"employee_id":eid,"first_name":first,"last_name":last or None,"work_email":email,"department_id":int(dept),"designation":designation,"manager_employee_id":manager or None,"location_city":city or None,"location_state":state or None,"country":country or None,"employment_type":emp_type,"joining_date":joining.isoformat(),"employment_status":"Active","temporary_password":temp_pw,"role":account_role}
        try: st.success(api("POST","/hr/employees",token,json=payload)["message"])
        except Exception as e: st.error(str(e))
    st.divider()
    st.subheader("Edit Existing Employee")
    with st.form("edit_employee"):
        edit_id = st.text_input("Employee ID to edit")
        edit_designation = st.text_input("New designation (leave blank to keep unchanged)")
        edit_status = st.selectbox("Employment status", ["No change","Active","Inactive"])
        edit_email = st.text_input("New official email (optional)")
        edit = st.form_submit_button("Save changes")
    if edit:
        changes={}
        if edit_designation: changes["designation"]=edit_designation
        if edit_status!="No change": changes["employment_status"]=edit_status
        if edit_email: changes["work_email"]=edit_email
        if changes:
            try: st.success(api("PUT",f"/hr/employees/{edit_id}",token,json=changes)["message"])
            except Exception as e: st.error(str(e))

elif page == "Employee Information":
    eid = st.text_input("Employee ID to look up")
    if st.button("Find employee"):
        try: st.json(api("GET",f"/hr/employees/{eid}",token)["data"])
        except Exception as e: st.error(str(e))

elif page == "Pending Leave Applications":
    if st.button("Refresh pending requests"):
        try:
            result=api("GET","/hr/leave/pending",token)
            st.dataframe(result["requests"],use_container_width=True)
        except Exception as e: st.error(str(e))

elif page == "Leave Approvals":
    try:
        result=api("GET","/hr/leave/pending",token)
        st.dataframe(result["requests"],use_container_width=True)
        with st.form("leave_decision"):
            leave_id=st.text_input("Leave ID")
            decision=st.selectbox("Decision",["Approved","Rejected"])
            submit=st.form_submit_button("Submit decision")
        if submit:
            st.success(api("PUT",f"/hr/leave/{leave_id}/decision",token,json={"decision":decision})["message"])
    except Exception as e: st.error(str(e))

elif page == "User Agreement Management":
    st.subheader("Publish a new User Agreement")
    with st.form("publish_agreement"):
        version=st.text_input("Version",placeholder="1.0")
        title=st.text_input("Agreement title")
        content=st.text_area("Agreement content",height=260)
        publish=st.form_submit_button("Publish agreement",type="primary")
    if publish:
        try: st.success(api("POST","/hr/agreements/publish",token,json={"version":version,"title":title,"content":content})["message"])
        except Exception as e: st.error(str(e))

else:
    st.info("This section is reserved for the next implementation step. The navigation is role-restricted; corresponding backend APIs will be added before enabling data access.")
