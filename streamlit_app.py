import base64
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
DOCUMENT_UPLOAD_URL = f"{BASE_URL}/documents/upload"
DOCUMENTS_URL = f"{BASE_URL}/documents"

# Optional: save your own banking photo here to replace the classical-bank
# illustration. A soft ivory veil is applied so text stays readable.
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
# 4. Custom CSS (classic navy / ivory / gold)
# ----------------------------------

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@500;600;700&family=Lora:ital,wght@0,400;0,500;0,600;1,400&display=swap');

:root {
    --ivory: #faf6ee;
    --paper: #ffffff;
    --navy: #0b1f3a;
    --navy-2: #14335c;
    --gold: #b08d3c;
    --gold-light: #d9bf7a;
    --ink: #1c2a40;
    --muted: #6b7790;
    --green: #2e6b4f;
}

/* ---------- Base ---------- */
html, body, .stApp, .stMarkdown, p, li, label, input, textarea, button {
    font-family: 'Lora', Georgia, serif;
}
.stApp {
    background:
        linear-gradient(180deg, rgba(250,246,238,.80) 0%, rgba(250,246,238,.93) 55%, rgba(250,246,238,.97) 100%),
        url("__BG__") center bottom / cover fixed no-repeat;
    color: var(--ink);
}
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2rem; max-width: 1150px; }
h1, h2, h3, h4 {
    font-family: 'Playfair Display', Georgia, serif !important;
    color: var(--navy) !important;
    letter-spacing: .3px;
}
.stApp p, .stApp li, .stApp label { color: var(--ink); }

/* ---------- Hero ---------- */
.hero {
    background: var(--paper);
    border: 1px solid var(--gold-light);
    outline: 1px solid var(--gold-light);
    outline-offset: 5px;
    border-radius: 4px;
    padding: 30px 24px 24px 24px;
    text-align: center;
    box-shadow: 0 10px 30px rgba(11,31,58,.08);
    margin: 6px 6px 26px 6px;
}
.hero-title {
    font-family: 'Playfair Display', Georgia, serif;
    font-size: 40px; font-weight: 700; color: var(--navy); letter-spacing: 1px;
}
.hero-sub { font-style: italic; color: var(--muted); font-size: 16px; margin-top: 6px; }
.ornament {
    display: flex; align-items: center; justify-content: center; gap: 14px;
    color: var(--gold); margin: 14px auto 8px auto; max-width: 340px;
}
.ornament span.line { flex: 1; height: 1px; background: var(--gold-light); }
.hero-tags {
    font-size: 12px; letter-spacing: 2.5px; text-transform: uppercase; color: var(--gold);
}

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #08172d 0%, #0b1f3a 100%);
    border-right: 2px solid var(--gold);
}
section[data-testid="stSidebar"] * { color: var(--ivory) !important; }
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    font-family: 'Playfair Display', Georgia, serif !important;
    color: var(--gold-light) !important;
}
section[data-testid="stSidebar"] hr { border-color: rgba(217,191,122,.35); }
.side-item {
    padding: 8px 4px; border-bottom: 1px solid rgba(217,191,122,.18); font-size: 14px;
}
.side-item b.dia { color: var(--gold-light) !important; margin-right: 8px; }
.status-ok  { color: #8fd3a8 !important; font-weight: 600; }
.status-bad { color: #ff9a9a !important; font-weight: 600; }
section[data-testid="stSidebar"] .stButton > button {
    background: transparent; border: 1px solid var(--gold-light);
    color: var(--ivory) !important; border-radius: 3px;
}
section[data-testid="stSidebar"] .stButton > button:hover {
    background: var(--gold); border-color: var(--gold);
}

/* ---------- Tabs ---------- */
.stTabs [data-baseweb="tab-list"] { gap: 28px; border-bottom: 1px solid var(--gold-light); }
.stTabs [data-baseweb="tab"] {
    background: transparent; padding: 10px 4px; color: var(--muted);
    font-family: 'Playfair Display', Georgia, serif; font-size: 18px;
}
.stTabs [aria-selected="true"] { color: var(--navy) !important; }
.stTabs [data-baseweb="tab-highlight"] { background-color: var(--gold) !important; height: 3px; }

/* ---------- Chat ---------- */
.stChatMessage {
    background: var(--paper);
    border: 1px solid #e7dcc2;
    border-radius: 4px;
    box-shadow: 0 4px 14px rgba(11,31,58,.05);
}
.stChatMessage p { color: var(--ink); }
[data-testid="stChatInput"] {
    background: var(--paper); border: 1px solid var(--gold-light); border-radius: 4px;
}
[data-testid="stChatInput"]:focus-within {
    border-color: var(--gold); box-shadow: 0 0 0 2px rgba(176,141,60,.25);
}
[data-testid="stChatInput"] textarea {
    color: #ffffff !important;
    caret-color: #ffffff;
}
/* Keep the chat box fixed at the bottom of the window */
div[data-testid="stChatInput"] {
    position: fixed;
    bottom: 1rem;
    left: 21%;
    right: 3%;
    width: auto;
    transform: none;
    z-index: 1000;
    background: var(--paper);
}

/* Leave room so the last message can scroll above the fixed box */
.block-container {
    padding-bottom: 8rem;
}

/* ---------- Buttons ---------- */
.stButton > button {
    background: var(--paper); color: var(--navy);
    border: 1px solid var(--gold); border-radius: 3px;
    font-family: 'Lora', Georgia, serif; transition: all .2s ease;
}
.stButton > button:hover {
    background: var(--navy); color: var(--gold-light); border-color: var(--navy);
    box-shadow: 0 6px 16px rgba(11,31,58,.18);
}
.stButton > button[kind="primary"] {
    background: var(--navy); color: var(--gold-light);
    border: 1px solid var(--gold); letter-spacing: 1px; font-weight: 600;
}
.stButton > button[kind="primary"]:hover { background: var(--gold); color: var(--navy); }

/* ---------- Uploader ---------- */
[data-testid="stFileUploaderDropzone"] {
    background: var(--paper); border: 1.5px dashed var(--gold); border-radius: 4px;
}
[data-testid="stFileUploaderDropzone"] * { color: var(--ink); }
[data-testid="stFileUploaderDropzone"] button {
    background: var(--navy); color: var(--gold-light); border: none; border-radius: 3px;
}

/* ---------- Cards ---------- */
.doc-card {
    background: var(--paper); border: 1px solid #e7dcc2; border-left: 4px solid var(--gold);
    border-radius: 3px; padding: 12px 18px; margin-bottom: 10px;
    box-shadow: 0 3px 10px rgba(11,31,58,.05);
}
.doc-name { font-family: 'Playfair Display', Georgia, serif; font-size: 17px; color: var(--navy); font-weight: 600; }
.doc-meta { color: var(--muted); font-size: 13px; margin-top: 2px; }
.ok   { color: var(--green); font-weight: 600; }
.wait { color: var(--gold);  font-weight: 600; }
.metric-card {
    background: var(--paper); border: 1px solid #e7dcc2; border-top: 3px solid var(--gold);
    border-radius: 3px; padding: 16px; text-align: center;
    box-shadow: 0 4px 14px rgba(11,31,58,.06);
}
.metric-num { font-family: 'Playfair Display', Georgia, serif; font-size: 32px; font-weight: 700; color: var(--navy); }
.metric-label { color: var(--muted); font-size: 12px; letter-spacing: 1.5px; text-transform: uppercase; }

[data-testid="stAlert"] {
    background: #fffdf7; border: 1px solid var(--gold-light); border-radius: 3px; color: var(--ink);
}
hr { border-color: var(--gold-light) !important; }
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

# ----------------------------------
# 7. Sidebar
# ----------------------------------

with st.sidebar:
    st.markdown("## 🏛️ HR Assistant")
    st.caption("Counsel for the employees of the bank")
    st.divider()

    if backend_online:
        st.markdown('<div class="side-item">Backend &nbsp;<span class="status-ok">● Online</span></div>',
                    unsafe_allow_html=True)
    else:
        st.markdown('<div class="side-item">Backend &nbsp;<span class="status-bad">● Offline</span></div>',
                    unsafe_allow_html=True)
    document_count = len(documents) if not documents_error else "Unavailable"
    st.markdown(f'<div class="side-item">Documents in agent &nbsp;<b>{document_count}</b></div>',
                unsafe_allow_html=True)

    st.divider()
    st.subheader("Services")
    for item in ["HR Policy Information", "Leave Management", "Attendance",
                 "Payroll Queries", "Employee Work Documents", "Employee Support"]:
        st.markdown(f'<div class="side-item"><b class="dia">◆</b>{item}</div>', unsafe_allow_html=True)

    st.divider()
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.foundry_conversation_id = None
        st.rerun()

    st.caption("AI HR Assistant · Version 3.0")

# ----------------------------------
# 8. Header
# ----------------------------------

st.markdown(
    """
    <div class="hero">
        <div class="hero-title">AI HR Assistant</div>
        <div class="hero-sub">A refined companion for every human-resources question in the bank</div>
        <div class="ornament"><span class="line"></span>◆<span class="line"></span></div>
        <div class="hero-tags">Secure &nbsp;·&nbsp; Document-grounded &nbsp;·&nbsp; Confidential</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ----------------------------------
# 9. Tabs
# ----------------------------------

chat_tab, documents_tab = st.tabs(["Conversation", "Knowledge Base"])

# ============ CHAT ============
with chat_tab:

    if not st.session_state.messages:
        st.info(
            "Welcome. Ask about HR policies, leave, attendance, payroll, "
            "or any document you have added to the knowledge base."
        )
        st.markdown("*Suggested questions*")
        cols = st.columns(len(QUICK_PROMPTS))
        for col, (label, prompt_text) in zip(cols, QUICK_PROMPTS.items()):
            if col.button(label, use_container_width=True, key=f"qp_{label}"):
                st.session_state.pending_prompt = prompt_text
                st.rerun()

    for message in st.session_state.messages:
        avatar = "👤" if message["role"] == "user" else "🏛️"
        with st.chat_message(message["role"], avatar=avatar):
            st.markdown(message["content"])

    user_input = st.chat_input("Ask your HR-related question...")
    prompt = user_input or st.session_state.pending_prompt
    st.session_state.pending_prompt = None

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})

        with st.spinner("Consulting the Foundry agent..."):
            answer, st.session_state.foundry_conversation_id = ask_backend(
                prompt, st.session_state.foundry_conversation_id
            )

        st.session_state.messages.append({"role": "assistant", "content": answer})
        st.rerun()

# ============ KNOWLEDGE BASE ============
with documents_tab:

    total_kb = sum(d.get("size_kb", 0) for d in documents)
    ready = sum(1 for d in documents if d.get("status") == "completed")

    c1, c2, c3 = st.columns(3)
    for col, num, label in [
        (c1, f"{len(documents)}", "Documents"),
        (c2, f"{total_kb:,.0f} KB", "Total size"),
        (c3, f"{ready}", "Indexed in agent"),
    ]:
        col.markdown(
            f'<div class="metric-card"><div class="metric-num">{num}</div>'
            f'<div class="metric-label">{label}</div></div>',
            unsafe_allow_html=True,
        )

    st.write("")
    st.subheader("Add documents to the Foundry agent")
    st.write(
        "Upload employee work documents, procedures, policies and role descriptions. "
        "They are stored in your Azure AI Foundry agent so it can answer from them."
    )
    st.caption("Supported: PDF, TXT, DOCX, MD. Scanned PDFs without selectable text are not supported.")

    uploaded_files = st.file_uploader(
        "Select one or more documents",
        type=["pdf", "txt", "docx", "md"],
        accept_multiple_files=True,
        key="hr_documents",
    )

    if st.button(
        "Upload to Foundry agent",
        type="primary",
        disabled=not uploaded_files,
        key="upload_hr_documents",
        use_container_width=True,
    ):
        progress = st.progress(0.0, text="Starting upload...")
        done = False

        for i, uploaded_file in enumerate(uploaded_files, start=1):
            progress.progress((i - 1) / len(uploaded_files), text=f"Uploading {uploaded_file.name}...")
            try:
                response = requests.post(
                    DOCUMENT_UPLOAD_URL,
                    files={"file": (uploaded_file.name, uploaded_file.getvalue(),
                                    uploaded_file.type or "application/octet-stream")},
                    timeout=300,  # Foundry indexing can take a while
                )
                response.raise_for_status()
                result = response.json()
                st.success(f"{result['filename']} is now part of the agent's knowledge base.")
                done = True

            except requests.exceptions.ConnectionError:
                st.error("Unable to reach FastAPI. Start the backend, then try again.")
                break
            except requests.exceptions.Timeout:
                st.error(f"Uploading {uploaded_file.name} timed out.")
            except requests.exceptions.RequestException as error:
                detail = ""
                if error.response is not None:
                    try:
                        detail = error.response.json().get("detail", "")
                    except ValueError:
                        detail = error.response.text
                st.error(f"Could not upload {uploaded_file.name}: {detail or error}")
            except (ValueError, KeyError):
                st.error(f"The backend returned an invalid response for {uploaded_file.name}.")

        progress.progress(1.0, text="Done")
        if done:
            st.toast("Knowledge base updated", icon="✅")
            st.rerun()

    st.divider()
    st.subheader("Documents in the agent")

    if documents_error:
        st.warning(f"Could not load documents from the Foundry File Search store: {documents_error}")

    if not documents and not documents_error:
        st.info("No documents yet. Upload your first file above.")
    elif documents:
        for doc in documents:
            col_a, col_b = st.columns([7, 1])
            with col_a:
                if doc.get("status") == "completed":
                    status_html = '<span class="ok">✔ Indexed</span>'
                else:
                    status_html = f'<span class="wait">◌ {doc.get("status", "unknown")}</span>'
                safe_filename = html_escape(str(doc.get("filename", "Unnamed document")))
                st.markdown(
                    f'<div class="doc-card"><div class="doc-name">{safe_filename}</div>'
                    f'<div class="doc-meta">{status_html} &nbsp;·&nbsp; '
                    f'{doc.get("size_kb", 0):,.1f} KB &nbsp;·&nbsp; '
                    f'{doc.get("uploaded_at", "")[:16].replace("T", " ")}</div></div>',
                    unsafe_allow_html=True,
                )
            with col_b:
                if st.button("Remove", key=f"del_{doc['id']}", help="Remove from agent"):
                    try:
                        requests.delete(f"{DOCUMENTS_URL}/{doc['id']}", timeout=60).raise_for_status()
                        st.rerun()
                    except requests.exceptions.RequestException as error:
                        st.error(f"Delete failed: {error}")
                        
