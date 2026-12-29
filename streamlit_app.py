import base64
import re
from html import escape as html_escape
from pathlib import Path

import requests
import streamlit as st

# ----------------------------------
# 1. Page Configuration
# ----------------------------------

st.set_page_config(
    page_title="AI HR Assistant",
    page_icon="🏛️",
    layout="wide",
)

# ----------------------------------
# 2. Backend Configuration
# ----------------------------------

BASE_URL = "http://127.0.0.1:8000"
HEALTH_URL = f"{BASE_URL}/health"
API_URL = f"{BASE_URL}/chat"
DOCUMENTS_URL = f"{BASE_URL}/documents"

# Optional: save your own banking photo here to replace the classical-bank
# illustration. A soft HDFC-blue veil is applied so text stays readable.
BACKGROUND_IMAGE_PATH = Path("assets/bank_bg.jpg")

QUICK_PROMPTS = {
    "Leave policy": "What is the leave policy for bank employees?",
    "Working hours": "What are the standard working hours and attendance rules?",
    "Payroll": "How is salary processed and when are payslips issued?",
    "Roles & duties": "What are the key responsibilities of my role?",
}


# ----------------------------------
# 3. Background: classical bank facade
# ----------------------------------

def build_bank_svg() -> str:
    """Line illustration of a classical bank building, drawn in navy."""
    w, h = 1600, 900
    navy = "#0b1f3a"
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
         f'preserveAspectRatio="xMidYMax slice">']
    p.append(f'<rect width="{w}" height="{h}" fill="#faf6ee"/>')

    # fine paper pattern
    for y in range(0, h, 40):
        p.append(f'<line x1="0" y1="{y}" x2="{w}" y2="{y}" stroke="#d9bf7a" stroke-width="0.6" opacity=".18"/>')

    stroke = f'stroke="{navy}" stroke-width="2.5" fill="{navy}" fill-opacity=".05" stroke-opacity=".28"'

    # pediment
    p.append(f'<polygon points="380,350 800,170 1220,350" {stroke}/>')
    p.append(f'<polygon points="470,335 800,205 1130,335" fill="none" stroke="{navy}" stroke-opacity=".18" stroke-width="1.5"/>')
    p.append(f'<circle cx="800" cy="290" r="34" fill="none" stroke="{navy}" stroke-opacity=".25" stroke-width="2"/>')
    # entablature
    p.append(f'<rect x="360" y="350" width="880" height="26" {stroke}/>')
    p.append(f'<rect x="350" y="376" width="900" height="16" {stroke}/>')

    # columns
    for i in range(8):
        cx = 430 + i * 106
        p.append(f'<rect x="{cx-30}" y="392" width="60" height="16" {stroke}/>')       # capital
        p.append(f'<rect x="{cx-22}" y="408" width="44" height="372" {stroke}/>')      # shaft
        for fx in (-11, 0, 11):                                                        # fluting
            p.append(f'<line x1="{cx+fx}" y1="410" x2="{cx+fx}" y2="778" stroke="{navy}" stroke-opacity=".14" stroke-width="1.5"/>')
        p.append(f'<rect x="{cx-30}" y="780" width="60" height="16" {stroke}/>')       # base

    # steps
    for k in range(5):
        p.append(f'<rect x="{330-k*30}" y="{796+k*21}" width="{940+k*60}" height="21" {stroke}/>')

    # ornamental coin in each corner
    for cx, cy in [(120, 130), (1480, 130)]:
        p.append(f'<circle cx="{cx}" cy="{cy}" r="52" fill="none" stroke="#b08d3c" stroke-opacity=".35" stroke-width="2"/>')
        p.append(f'<circle cx="{cx}" cy="{cy}" r="42" fill="none" stroke="#b08d3c" stroke-opacity=".25" stroke-width="1"/>')
        p.append(f'<text x="{cx}" y="{cy+14}" text-anchor="middle" font-size="40" '
                 f'font-family="Georgia, serif" fill="#b08d3c" fill-opacity=".45">$</text>')
    p.append("</svg>")
    return "".join(p)


@st.cache_data
def background_data_uri() -> str:
    if BACKGROUND_IMAGE_PATH.exists():
        ext = BACKGROUND_IMAGE_PATH.suffix.lstrip(".").lower().replace("jpg", "jpeg")
        data = base64.b64encode(BACKGROUND_IMAGE_PATH.read_bytes()).decode()
        return f"data:image/{ext};base64,{data}"
    data = base64.b64encode(build_bank_svg().encode()).decode()
    return f"data:image/svg+xml;base64,{data}"


# ----------------------------------
# 4. Custom CSS (classic navy / ivory / gold + HDFC blue background)
# ----------------------------------

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root {
    --blue: #4B9FE8;
    --blue-dark: #1769AA;
    --blue-soft: #EAF5FF;
    --blue-border: #CFE6FA;
    --white: #FFFFFF;
    --ink: #18324B;
    --muted: #647A90;
    --green: #16845B;
}
html, body, .stApp, p, li, label, input, textarea, button, [class*="st-"] {
    font-family: 'Inter', sans-serif;
}
.stApp { background: #F7FBFF; color: var(--ink); }
header[data-testid="stHeader"] { background: rgba(255,255,255,.92); }
.block-container { padding-top: 1.8rem; padding-bottom: 8rem; max-width: 1250px; }
h1, h2, h3, h4 { color: var(--ink) !important; font-family: 'Inter', sans-serif !important; font-weight: 700 !important; }
.stApp p, .stApp li, .stApp label { color: var(--ink); }
.hero {
    background: linear-gradient(135deg, #FFFFFF 0%, #EAF5FF 100%);
    border: 1px solid var(--blue-border); border-radius: 22px;
    padding: 30px 24px; text-align: center;
    box-shadow: 0 8px 28px rgba(35,112,175,.08); margin: 6px 0 24px;
}
.hero-title { font-size: 36px; font-weight: 800; color: var(--blue-dark); letter-spacing: -.8px; }
.hero-sub { color: var(--muted); font-size: 15px; margin-top: 8px; }
.ornament { display:flex; align-items:center; justify-content:center; gap:14px; color:var(--blue); margin:14px auto 8px; max-width:300px; }
.ornament span.line { flex:1; height:1px; background:var(--blue-border); }
.hero-tags { font-size:11px; letter-spacing:1.8px; text-transform:uppercase; color:var(--blue-dark); font-weight:700; }
section[data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid var(--blue-border); }
section[data-testid="stSidebar"] * { color: var(--ink) !important; }
section[data-testid="stSidebar"] h1, section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3 { color:var(--blue-dark) !important; }
section[data-testid="stSidebar"] hr { border-color:var(--blue-border); }
.side-item { padding:9px 5px; border-bottom:1px solid #EDF4FA; font-size:14px; }
.side-item b.dia { color:var(--blue-dark) !important; margin-right:8px; }
.status-ok { color:#16845B !important; font-weight:700; }
.status-bad { color:#C23B48 !important; font-weight:700; }
section[data-testid="stSidebar"] .stButton > button { background:#F1F8FE; border:1px solid var(--blue-border); color:var(--blue-dark) !important; border-radius:10px; }
section[data-testid="stSidebar"] .stButton > button:hover { background:var(--blue-soft); border-color:var(--blue); }
.stTabs [data-baseweb="tab-list"] { gap:18px; border-bottom:1px solid var(--blue-border); }
.stTabs [data-baseweb="tab"] { background:transparent; padding:10px 8px; color:var(--muted); font-size:15px; font-weight:600; }
.stTabs [aria-selected="true"] { color:var(--blue-dark) !important; }
.stTabs [data-baseweb="tab-highlight"] { background-color:var(--blue) !important; height:3px; }
.stChatMessage { background:#FFFFFF; border:1px solid var(--blue-border); border-radius:16px; box-shadow:0 4px 14px rgba(35,112,175,.05); }
.stChatMessage p { color:var(--ink); }
[data-testid="stChatInput"] { background:#FFFFFF; border:1px solid var(--blue-border); border-radius:14px; }
[data-testid="stChatInput"]:focus-within { border-color:var(--blue); box-shadow:0 0 0 3px rgba(75,159,232,.14); }
[data-testid="stChatInput"] textarea { color:var(--ink) !important; caret-color:var(--blue-dark); }
div[data-testid="stChatInput"] { position:fixed; bottom:1rem; left:21%; right:3%; width:auto; transform:none; z-index:1000; background:#FFFFFF; }
.stButton > button { background:#FFFFFF; color:var(--blue-dark); border:1px solid var(--blue-border); border-radius:10px; font-weight:600; transition:all .18s ease; }
.stButton > button:hover { background:var(--blue-soft); color:var(--blue-dark); border-color:var(--blue); box-shadow:0 4px 12px rgba(35,112,175,.10); }
.stButton > button[kind="primary"] { background:var(--blue); color:#FFFFFF; border:1px solid var(--blue); font-weight:700; }
.stButton > button[kind="primary"]:hover { background:var(--blue-dark); color:#FFFFFF; border-color:var(--blue-dark); }
[data-testid="stFileUploaderDropzone"] { background:#FFFFFF; border:1.5px dashed var(--blue); border-radius:12px; }
[data-testid="stFileUploaderDropzone"] * { color:var(--ink); }
[data-testid="stFileUploaderDropzone"] button { background:var(--blue-soft); color:var(--blue-dark); border:1px solid var(--blue-border); border-radius:8px; }
.doc-card, .metric-card { background:#FFFFFF; border:1px solid var(--blue-border); border-radius:14px; padding:16px 18px; margin-bottom:12px; box-shadow:0 4px 14px rgba(35,112,175,.05); }
.doc-card { border-left:4px solid var(--blue); }
.doc-name { font-size:16px; color:var(--blue-dark); font-weight:700; }
.doc-meta, .metric-label { color:var(--muted); font-size:12px; }
.ok { color:var(--green); font-weight:700; }
.wait { color:#B7791F; font-weight:700; }
.metric-card { border-top:3px solid var(--blue); text-align:center; }
.metric-num { font-size:30px; font-weight:800; color:var(--blue-dark); }
.metric-label { letter-spacing:1px; text-transform:uppercase; }
[data-testid="stAlert"] { background:#F0F8FF; border:1px solid var(--blue-border); border-radius:12px; color:var(--ink); }
hr { border-color:var(--blue-border) !important; }
/* Centred modal pop-ups */
div[data-testid="stDialog"] > div { border:1px solid var(--blue-border); border-radius:20px; box-shadow:0 18px 55px rgba(24,75,115,.20); }
div[data-testid="stDialog"] [data-testid="stVerticalBlock"] { gap: .8rem; }
div[data-testid="stDialog"] h1, div[data-testid="stDialog"] h2, div[data-testid="stDialog"] h3 { color:var(--blue-dark) !important; }
</style>
"""

st.markdown(CSS.replace("__BG__", background_data_uri()), unsafe_allow_html=True)


# ----------------------------------
# 5. Helpers
# ----------------------------------

def check_backend():
    """Return whether the FastAPI process is responding."""
    try:
        r = requests.get(HEALTH_URL, timeout=3)
        r.raise_for_status()
        return r.json().get("status") == "online"
    except (requests.exceptions.RequestException, ValueError):
        return False


def fetch_documents():
    """Return (documents, error); document listing is separate from API health."""
    try:
        response = requests.get(DOCUMENTS_URL, timeout=10)
        response.raise_for_status()
        return response.json(), None
    except requests.exceptions.RequestException as error:
        detail = ""
        if error.response is not None:
            try:
                detail = error.response.json().get("detail", "")
            except ValueError:
                detail = error.response.text
        return [], detail or str(error)
    except ValueError:
        return [], "The backend returned an invalid document list."


def ask_backend(prompt: str, conversation_id: str | None):
    payload = {"message": prompt}
    if conversation_id:
        payload["conversation_id"] = conversation_id

    try:
        response = requests.post(API_URL, json=payload, timeout=300)
        response.raise_for_status()
        result = response.json()
        answer = result.get("response")
        if not isinstance(answer, str) or not answer.strip():
            return "The Foundry agent returned an empty answer. Check that the agent is configured with File Search and has a ready vector store.", conversation_id
        return answer, result.get("conversation_id", conversation_id)
    except requests.exceptions.ConnectionError:
        return "Unable to connect to FastAPI. Please make sure the backend is running.", conversation_id
    except requests.exceptions.Timeout:
        return "The request timed out while waiting for the Foundry agent. Please try again.", conversation_id
    except requests.exceptions.RequestException as error:
        detail = ""
        if error.response is not None:
            try:
                detail = error.response.json().get("detail", "")
            except ValueError:
                detail = error.response.text
        return f"The Foundry request failed: {detail or error}", conversation_id
    except (ValueError, KeyError):
        return "The backend returned an invalid response.", conversation_id


def fetch_employee_data(employee_id: str, service: str):
    """
    Fetch employee information from the FastAPI backend,
    which retrieves the records from Azure SQL.
    """

    endpoint_mapping = {
        "employee": f"/employees/{employee_id}",
        "leave": f"/employees/{employee_id}/leave",
        "attendance": f"/employees/{employee_id}/attendance",
        "payroll": f"/employees/{employee_id}/payroll",
    }

    if service not in endpoint_mapping:
        return None, "Invalid employee service selected."

    url = f"{BASE_URL}{endpoint_mapping[service]}"

    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()

        result = response.json()

        if not isinstance(result, dict):
            return None, "Invalid response received from FastAPI."

        if result.get("success") is False:
            return None, result.get("detail", "Unable to fetch employee data.")

        return result, None

    except requests.exceptions.ConnectionError:
        return None, "Cannot connect to FastAPI. Check whether the backend is running."

    except requests.exceptions.Timeout:
        return None, "Database request timed out. Please try again."

    except requests.exceptions.HTTPError:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text

        return None, f"API error ({response.status_code}): {detail}"

    except requests.exceptions.RequestException as error:
        return None, f"Request failed: {error}"

    except ValueError:
        return None, "FastAPI returned invalid JSON."


# ----------------------------------
# HR Dashboard API Helpers
# ----------------------------------

def verify_hr_employee(employee_id: str):
    """Verify whether an employee has active HR access."""

    try:
        response = requests.get(
            f"{BASE_URL}/hr/{employee_id}",
            timeout=15
        )
        response.raise_for_status()

        result = response.json()
        return result.get("data", result), None

    except requests.exceptions.HTTPError:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text

        return None, f"HR verification failed: {detail}"

    except requests.exceptions.RequestException as error:
        return None, f"Unable to connect to HR service: {error}"

    except ValueError:
        return None, "Invalid response received from HR service."


def fetch_pending_leave_requests():
    """Retrieve pending leave applications."""

    try:
        response = requests.get(
            f"{BASE_URL}/hr/leave/pending",
            timeout=30
        )
        response.raise_for_status()

        result = response.json()

        if isinstance(result, dict):
            result = result.get("data", result.get("requests", []))

        if not isinstance(result, list):
            return None, "Invalid pending leave response."

        return result, None

    except requests.exceptions.RequestException as error:
        return None, f"Unable to retrieve pending requests: {error}"

    except ValueError:
        return None, "FastAPI returned invalid JSON."


def submit_leave_decision(
    leave_id: str,
    approver_employee_id: str,
    decision: str
):
    """Approve or reject a pending leave request."""

    try:
        response = requests.put(
            f"{BASE_URL}/hr/leave/{leave_id}/decision",
            json={
                "approver_employee_id": approver_employee_id,
                "decision": decision
            },
            timeout=30
        )

        response.raise_for_status()
        return response.json(), None

    except requests.exceptions.HTTPError:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text

        return None, f"Decision failed: {detail}"

    except requests.exceptions.RequestException as error:
        return None, f"Unable to submit decision: {error}"

    except ValueError:
        return None, "FastAPI returned invalid JSON."


# ----------------------------------
# HR Dashboard API Helpers
# ----------------------------------

def verify_hr_employee(employee_id: str):
    """Verify whether an employee has active HR access."""

    try:
        response = requests.get(
            f"{BASE_URL}/hr/{employee_id}",
            timeout=15
        )
        response.raise_for_status()

        result = response.json()
        return result.get("data", result), None

    except requests.exceptions.HTTPError:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text

        return None, f"HR verification failed: {detail}"

    except requests.exceptions.RequestException as error:
        return None, f"Unable to connect to HR service: {error}"

    except ValueError:
        return None, "Invalid response received from HR service."


def fetch_pending_leave_requests():
    """Retrieve pending leave applications."""

    try:
        response = requests.get(
            f"{BASE_URL}/hr/leave/pending",
            timeout=30
        )
        response.raise_for_status()

        result = response.json()

        if isinstance(result, dict):
            result = result.get("data", result.get("requests", []))

        if not isinstance(result, list):
            return None, "Invalid pending leave response."

        return result, None

    except requests.exceptions.RequestException as error:
        return None, f"Unable to retrieve pending requests: {error}"

    except ValueError:
        return None, "FastAPI returned invalid JSON."


def submit_leave_decision(
    leave_id: str,
    approver_employee_id: str,
    decision: str
):
    """Approve or reject a pending leave request."""

    try:
        response = requests.put(
            f"{BASE_URL}/hr/leave/{leave_id}/decision",
            json={
                "approver_employee_id": approver_employee_id,
                "decision": decision
            },
            timeout=30
        )

        response.raise_for_status()
        return response.json(), None

    except requests.exceptions.HTTPError:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text

        return None, f"Decision failed: {detail}"

    except requests.exceptions.RequestException as error:
        return None, f"Unable to submit decision: {error}"

    except ValueError:
        return None, "FastAPI returned invalid JSON."



def handle_prompt(prompt: str):
    with st.chat_message("user", avatar="👤"):
        st.markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("assistant", avatar="🏛️"):
        with st.spinner("Consulting the knowledge base..."):
            answer, conversation_id = ask_backend(
                prompt, st.session_state.foundry_conversation_id
            )
            st.session_state.foundry_conversation_id = conversation_id
        st.markdown(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer})


# ----------------------------------
# 6. Session state
# ----------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None
if "foundry_conversation_id" not in st.session_state:
    st.session_state.foundry_conversation_id = None

backend_online = check_backend()
documents, documents_error = fetch_documents()
if "hr_verified" not in st.session_state:
    st.session_state.hr_verified = None

if "refresh_hr_requests" not in st.session_state:
    st.session_state.refresh_hr_requests = True


# ----------------------------------
# 7. Employee and HR portal
# ----------------------------------

def submit_leave_application(employee_id, leave_type, start_date, end_date):
    """Submit a leave request through the existing FastAPI endpoint."""
    try:
        response = requests.post(
            f"{BASE_URL}/leave/apply",
            json={
                "employee_id": employee_id,
                "leave_type": leave_type,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
            },
            timeout=30,
        )
        response.raise_for_status()
        return response.json(), None
    except requests.exceptions.HTTPError:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        return None, f"Leave request failed: {detail}"
    except requests.exceptions.RequestException as error:
        return None, f"Unable to submit leave request: {error}"


def employee_display_name(employee):
    """Build a display name from common employee-table column names."""
    if not isinstance(employee, dict):
        return "Employee"

    for key in ("employee_name", "full_name", "name"):
        value = employee.get(key)
        if value and str(value).strip():
            return str(value).strip()

    first_name = employee.get("first_name") or employee.get("firstname") or ""
    last_name = employee.get("last_name") or employee.get("lastname") or ""
    combined = f"{first_name} {last_name}".strip()
    return combined or "Employee"


def show_employee_records(employee_id, service, heading):
    """Display the signed-in employee's records returned by FastAPI."""
    result, error = fetch_employee_data(employee_id, service)
    st.subheader(heading)

    if error:
        st.error(error)
        return

    data = result.get("data", result)
    if isinstance(data, list):
        if data:
            st.dataframe(data, use_container_width=True, hide_index=True)
        else:
            st.info("No records were found.")
    elif isinstance(data, dict):
        st.json(data)
    else:
        st.write(data)


# Initialise session state.
state_defaults = {
    "messages": [],
    "pending_prompt": None,
    "foundry_conversation_id": None,
    "hr_verified": None,
    "refresh_hr_requests": True,
    "employee_id": "",
    "employee_record": None,
    "employee_loaded": False,
}
for key, default_value in state_defaults.items():
    if key not in st.session_state:
        st.session_state[key] = default_value

backend_online = check_backend()
documents, documents_error = fetch_documents()

with st.sidebar:
    st.markdown("## 🏛️ HR Assistant")
    st.caption("Employee self-service and HR administration")
    st.divider()

    if backend_online:
        st.markdown(
            '<div class="side-item">Backend &nbsp;<span class="status-ok">● Online</span></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="side-item">Backend &nbsp;<span class="status-bad">● Offline</span></div>',
            unsafe_allow_html=True,
        )

    document_count = len(documents) if not documents_error else "Unavailable"
    st.markdown(
        f'<div class="side-item">Documents in agent &nbsp;<b>{document_count}</b></div>',
        unsafe_allow_html=True,
    )
    st.divider()

    selected_page = st.radio(
        "Choose a section",
        ["AI Assistant", "HR Dashboard"],
        key="selected_page",
    )
    st.divider()
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.foundry_conversation_id = None
        st.rerun()
    st.caption("AI HR Assistant · Version 4.1")


# ----------------------------------
# 8. Employee main interface
# ----------------------------------

if selected_page == "AI Assistant":
    st.markdown(
        """
        <div class="hero">
            <div class="hero-title">AI HR Assistant</div>
            <div class="hero-sub">Your confidential employee self-service portal</div>
            <div class="ornament"><span class="line"></span>◆<span class="line"></span></div>
            <div class="hero-tags">Secure · Document-grounded · Employee self-service</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()
    st.subheader("💬 Ask Anything to HR")
    st.caption(
        "Enter your Employee ID to load your employee services, or ask a question "
        "about HR policies, leave, attendance or payroll."
    )

    if not st.session_state.messages:
        cols = st.columns(len(QUICK_PROMPTS))
        for col, (label, prompt_text) in zip(cols, QUICK_PROMPTS.items()):
            if col.button(label, use_container_width=True, key=f"employee_qp_{label}"):
                st.session_state.pending_prompt = prompt_text
                st.rerun()

    for message in st.session_state.messages:
        avatar = "👤" if message["role"] == "user" else "🏛️"
        with st.chat_message(message["role"], avatar=avatar):
            st.markdown(message["content"])

    user_input = st.chat_input(
        "Enter Employee ID (e.g. EMP0002) or ask anything to HR..."
    )
    prompt = user_input or st.session_state.pending_prompt
    st.session_state.pending_prompt = None

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})

        # Recognise an employee ID in the same chat input bar.
        employee_id_match = re.fullmatch(
            r"(?i)\s*(EMP\d+)\s*", prompt
        )

        if employee_id_match:
            requested_id = employee_id_match.group(1).upper()
            with st.spinner("Finding your employee record..."):
                profile_result, profile_error = fetch_employee_data(
                    requested_id, "employee"
                )

            if profile_error:
                answer = (
                    f"I couldn't find an employee record for {requested_id}. "
                    "Please check the ID and try again."
                )
            else:
                profile = profile_result.get("data", profile_result)
                if not isinstance(profile, dict):
                    answer = (
                        "I received an unexpected employee record. "
                        "Please contact the HR team."
                    )
                else:
                    st.session_state.employee_id = requested_id
                    st.session_state.employee_record = profile
                    st.session_state.employee_loaded = True
                    employee_name = employee_display_name(profile)
                    answer = (
                        f"Hi {employee_name}! What can I do for you today? "
                        "Your employee services are available below: leave "
                        "management, attendance, payroll, salary hike requests "
                        "and your HR request history."
                    )

            st.session_state.messages.append(
                {"role": "assistant", "content": answer}
            )
            st.rerun()

        else:
            if not st.session_state.employee_loaded:
                answer = (
                    "Welcome to the AI HR Assistant. Please enter your Employee ID "
                    "in this chat first so I can load your employee services."
                )
            else:
                with st.spinner("Consulting the Foundry agent..."):
                    answer, conversation_id = ask_backend(
                        prompt, st.session_state.foundry_conversation_id
                    )
                    st.session_state.foundry_conversation_id = conversation_id

            st.session_state.messages.append(
                {"role": "assistant", "content": answer}
            )
            st.rerun()


    # Employee ID is entered in the same Ask Anything chat bar.
    # When an ID is submitted, fetch the employee record and answer in a sentence.
    employee_id = st.session_state.employee_id.strip()
    employee_record = st.session_state.employee_record

    if st.session_state.employee_loaded and employee_record:
        # Main-interface employee service menu appears after the employee ID
        # is recognised through the chat input.
        employee_name = employee_display_name(employee_record)
        st.markdown(
            f"### Employee Services for {html_escape(employee_name)}"
        )

        # Main-interface employee service menu: all services are visible here,
        # rather than hidden in the sidebar.
        st.markdown("## Employee Services")
        service_tabs = st.tabs([
            "📅 Leave Management",
            "🕒 Attendance",
            "💰 Payroll",
            "📈 Salary Hike Request",
            "📋 My HR Requests",
        ])

        with service_tabs[0]:
            st.subheader("Request Leave")
            st.caption("Submit a leave application and check your leave history.")
            with st.form("employee_leave_request_form"):
                st.text_input("Employee ID", value=employee_id, disabled=True)
                leave_type = st.selectbox(
                    "Leave Type",
                    ["Casual Leave", "Earned Leave", "Sick Leave", "Unpaid Leave"],
                )
                start_date = st.date_input("Start Date")
                end_date = st.date_input("End Date")
                leave_submitted = st.form_submit_button("Submit Leave Request", type="primary")

            if leave_submitted:
                if end_date < start_date:
                    st.error("End date cannot be earlier than start date.")
                else:
                    with st.spinner("Submitting your leave request..."):
                        leave_result, leave_error = submit_leave_application(
                            employee_id, leave_type, start_date, end_date
                        )
                    if leave_error:
                        st.error(leave_error)
                    else:
                        st.success("Your leave request was submitted successfully.")
                        st.json(leave_result.get("data", leave_result))

            st.divider()
            st.subheader("My Leave History")
            show_employee_records(employee_id, "leave", "Leave Records")

        with service_tabs[1]:
            show_employee_records(employee_id, "attendance", "My Attendance")

        with service_tabs[2]:
            st.warning(
                "Payroll information is sensitive. Production access must be protected "
                "by authenticated login and backend employee-ownership checks."
            )
            show_employee_records(employee_id, "payroll", "My Payroll Records")

        with service_tabs[3]:
            st.subheader("Request a Salary Review")
            st.info(
                "The request form is displayed, but submission is not active yet. "
                "The current FastAPI backend does not have a salary-hike request endpoint "
                "or a salary-hike database table."
            )
            with st.form("salary_hike_request_form"):
                st.text_input("Employee ID", value=employee_id, disabled=True)
                requested_salary = st.number_input(
                    "Requested Salary (₹)", min_value=0, step=1000
                )
                reason = st.text_area("Reason for Salary Review")
                comments = st.text_area("Additional Comments (optional)")
                st.form_submit_button("Submit Salary Hike Request", disabled=True)

        with service_tabs[4]:
            st.subheader("My HR Requests")
            st.info(
                "Your leave requests are shown in Leave Management. Salary-hike request "
                "tracking will be available after its backend API and database table are added."
            )
    else:
        st.info(
            "Enter your Employee ID in the Ask Anything bar below to open your "
            "employee services, or type an HR question."
        )



# ----------------------------------
# 9. HR-only dashboard area
# ----------------------------------

elif selected_page == "HR Dashboard":
    st.markdown(
        """
        <div class="hero">
            <div class="hero-title">HR Dashboard</div>
            <div class="hero-sub">Employee administration and leave monitoring</div>
            <div class="hero-tags">HR management · Leave approvals · Monitoring</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.subheader("HR Employee Verification")
    hr_employee_id = st.text_input(
        "Enter HR Employee ID",
        placeholder="Example: EMP0009",
        key="hr_employee_id_input",
    )

    if st.button("Verify HR Access", use_container_width=True):
        if hr_employee_id.strip():
            with st.spinner("Verifying HR employee..."):
                hr_result, hr_error = verify_hr_employee(hr_employee_id.strip())
            if hr_error:
                st.error(hr_error)
                st.session_state.hr_verified = None
            else:
                st.session_state.hr_verified = hr_result
                st.session_state.hr_verified_id = hr_employee_id.strip()
        else:
            st.warning("Please enter an HR Employee ID.")

    if st.session_state.get("hr_verified"):
        hr_data = st.session_state.hr_verified
        verified_hr_id = st.session_state.get("hr_verified_id", "")
        st.success("HR employee record verified.")
        st.json(hr_data)
        hr_role = str(hr_data.get("designation", ""))

        # Employee records are shown only inside the HR Dashboard.
        st.divider()
        st.subheader("Employee Information (HR Only)")
        st.caption("Search for an employee by ID to view their database record.")
        employee_lookup_col, employee_lookup_button_col = st.columns([3, 1])
        with employee_lookup_col:
            hr_lookup_employee_id = st.text_input(
                "Employee ID to search",
                placeholder="Example: EMP0001",
                key="hr_employee_lookup_id",
            )
        with employee_lookup_button_col:
            st.write("")
            st.write("")
            lookup_employee = st.button(
                "Fetch Employee",
                type="primary",
                use_container_width=True,
                key="hr_fetch_employee",
            )

        if lookup_employee:
            if not hr_lookup_employee_id.strip():
                st.warning("Enter an employee ID to search.")
            else:
                with st.spinner("Retrieving employee record from Azure SQL..."):
                    hr_employee_result, hr_employee_error = fetch_employee_data(
                        hr_lookup_employee_id.strip(), "employee"
                    )
                if hr_employee_error:
                    st.error(hr_employee_error)
                else:
                    hr_employee_data = hr_employee_result.get(
                        "data", hr_employee_result
                    )
                    if isinstance(hr_employee_data, dict):
                        st.success("Employee record retrieved.")
                        st.dataframe(
                            [
                                {"Field": key.replace("_", " ").title(), "Value": value}
                                for key, value in hr_employee_data.items()
                            ],
                            use_container_width=True,
                            hide_index=True,
                        )
                    else:
                        st.error("Unexpected employee record format returned by the API.")

        st.divider()
        st.subheader("Pending Leave Requests")
        if st.button("Refresh Pending Requests"):
            st.session_state.refresh_hr_requests = True

        if st.session_state.get("refresh_hr_requests", True):
            with st.spinner("Loading pending leave requests..."):
                pending_data, pending_error = fetch_pending_leave_requests()

            if pending_error:
                st.error(pending_error)
            elif pending_data:
                st.dataframe(pending_data, use_container_width=True, hide_index=True)
                if "HR Manager" in hr_role:
                    st.subheader("Leave Decision")
                    leave_id = st.text_input(
                        "Leave ID", placeholder="Example: LEV00800", key="hr_decision_leave_id"
                    )
                    decision = st.selectbox(
                        "Decision", ["Approved", "Rejected"], key="hr_leave_decision"
                    )
                    if st.button("Submit Decision", use_container_width=True):
                        if leave_id.strip():
                            with st.spinner("Updating leave request..."):
                                decision_result, decision_error = submit_leave_decision(
                                    leave_id.strip(), verified_hr_id, decision
                                )
                            if decision_error:
                                st.error(decision_error)
                            else:
                                st.success("Leave decision submitted successfully.")
                                st.json(decision_result)
                                st.session_state.refresh_hr_requests = True
                                st.rerun()
                        else:
                            st.warning("Please enter a Leave ID.")
                else:
                    st.info(
                        "HR Executives can view pending requests. "
                        "Only HR Managers can approve or reject."
                    )
            else:
                st.info("There are no pending leave requests.")

    st.warning(
        "Security note: current employee and HR screens use manually entered IDs. "
        "Before production, add authenticated login and enforce employee ownership and "
        "HR role permissions in the FastAPI backend."
    )
