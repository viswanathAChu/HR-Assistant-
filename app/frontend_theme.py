"""Presentation helpers for the Streamlit workspace."""

from html import escape

import streamlit as st


PAGE_ICONS = {
    "New Chat": "",
    "My Profile": "",
    "Account Security": "",
    "Leave Applications": "",
    "Attendance Records": "",
    "Payroll & Salary": "",
    "Salary Hike Requests": "",
    "HR Policies & Guidelines": "",
    "Employee Management": "",
    "Employee Information": "",
    "Pending Leave Applications": "",
    "Leave Approvals": "",
    "Attendance Management": "",
    "Payroll Management": "",
    "User Agreement Management": "",
}


HINDI = {
    "New Chat": "नई चैट", "My Profile": "मेरी प्रोफ़ाइल",
    "Account Security": "खाता सुरक्षा", "Leave Applications": "अवकाश आवेदन",
    "Attendance Records": "उपस्थिति रिकॉर्ड", "Payroll & Salary": "वेतन",
    "Salary Hike Requests": "वेतन वृद्धि अनुरोध", "HR Policies & Guidelines": "एचआर नीतियाँ और दिशानिर्देश",
    "Employee Management": "कर्मचारी प्रबंधन", "Employee Information": "कर्मचारी जानकारी",
    "Pending Leave Applications": "लंबित अवकाश आवेदन", "Leave Approvals": "अवकाश स्वीकृति",
    "Attendance Management": "उपस्थिति प्रबंधन", "Payroll Management": "वेतन प्रबंधन",
    "User Agreement Management": "उपयोगकर्ता समझौते", "Workspace": "कार्यस्थल",
    "Find a page": "पृष्ठ खोजें", "Language": "भाषा", "Appearance": "दिखावट",
    "Navigation": "नेविगेशन", "Log out": "लॉग आउट", "Quick access": "त्वरित पहुँच",
    "HR workspace": "एचआर कार्यस्थल", "Employee workspace": "कर्मचारी कार्यस्थल",
    "Your HR services in one place": "आपकी एचआर सेवाएँ एक ही जगह",
    "Employee ID": "कर्मचारी आईडी",
    "Open a tool": "टूल खोलें", "Available sections": "उपलब्ध अनुभाग",
    "HR Assistant Chatbot": "एचआर असिस्टेंट चैटबॉट", "My Employee Profile": "मेरी कर्मचारी प्रोफ़ाइल",
    "Apply for Leave": "अवकाश के लिए आवेदन", "My Leave History": "मेरे अवकाश का इतिहास",
    "Ask questions about HR policies, leave, attendance, payroll and workplace guidelines.":
        "एचआर नीतियों, अवकाश, उपस्थिति, वेतन और कार्यस्थल दिशानिर्देशों के बारे में पूछें।",
    "Ask your HR Assistant...": "अपने एचआर असिस्टेंट से पूछें...",
    "Change Password": "पासवर्ड बदलें", "Add New Employee": "नया कर्मचारी जोड़ें",
    "Edit Existing Employee": "कर्मचारी संपादित करें",
}


def tr(label):
    return HINDI.get(label, label) if st.session_state.get("ui_language") == "Hindi" else label


def page_label(page):
    return f"{PAGE_ICONS.get(page, '•')}  {tr(page)}"


def navigate(page):
    st.session_state["workspace_page"] = page


def select_search_result():
    page = st.session_state.get("workspace_search")
    if page:
        navigate(page)
    st.session_state["workspace_search"] = ""


def top_bar(items, user, role):
    with st.container(key="workspace_topbar"):
        search, language, appearance, identity = st.columns([3.2, 1.3, 1.3, 2.1], vertical_alignment="bottom")
        with search:
            st.selectbox(tr("Find a page"), [""] + items, key="workspace_search",
                         format_func=lambda p: page_label(p) if p else tr("Find a page"),
                         on_change=select_search_result, label_visibility="collapsed")
        with language:
            st.selectbox(tr("Language"), ["English", "Hindi"], key="ui_language")
        with appearance:
            st.selectbox(tr("Appearance"), ["Light", "Dark"], key="ui_appearance")
        with identity:
            name = str(user.get("full_name", "User"))
            initials = "".join(part[0] for part in name.split()[:2]).upper() or "U"
            role_name = role.replace("_", " ").title()
            st.markdown(
                f'<div class="user-pill"><span class="avatar">{escape(initials)}</span>'
                f'<div><div class="user-name">{escape(name)}</div>'
                f'<div class="user-role">{escape(role_name)}</div></div></div>',
                unsafe_allow_html=True,
            )


def sidebar_brand():
    st.markdown(
        '<div class="brand-mark"><div class="brand-logo">✦</div><div>'
        '<div class="brand-name">HR Assistant</div>'
        '<div class="brand-caption">Employee workspace</div></div></div>',
        unsafe_allow_html=True,
    )


def banner(is_hr):
    title = tr("HR workspace" if is_hr else "Employee workspace")
    subtitle = tr("Your HR services in one place")
    st.markdown(
        f'<div class="workspace-banner"><div class="banner-eyebrow">HR ASSISTANT</div>'
        f'<h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>',
        unsafe_allow_html=True,
    )


def workspace_summary(items, user, is_hr):
    cards = [
        ("▦", tr("Available sections"), str(len(items))),
        ("◉", tr("Employee ID"), str(user.get("employee_id", "—"))),
        ("◈", tr("Workspace"), tr("HR workspace" if is_hr else "Employee workspace")),
    ]
    content = "".join(
        f'<div class="summary-card"><span class="shortcut-icon">{escape(icon)}</span>'
        f'<div><div class="summary-label">{escape(label)}</div>'
        f'<div class="summary-value">{escape(value)}</div></div></div>'
        for icon, label, value in cards
    )
    st.markdown(f'<div class="summary-grid">{content}</div>', unsafe_allow_html=True)


def tool_shortcuts(items):
    choices = [p for p in items if p != "New Chat"][:4]
    if not choices:
        return
    st.markdown(f'### {tr("Quick access")}')
    for col, page in zip(st.columns(len(choices)), choices):
        with col:
            st.markdown(
                f'<div class="shortcut-tile"><span class="shortcut-icon">'
                f'{escape(PAGE_ICONS.get(page, "•"))}</span>'
                f'<strong>{escape(tr(page))}</strong></div>', unsafe_allow_html=True,
            )
            st.button(tr("Open a tool"), key=f"shortcut_{page}",
                      on_click=navigate, args=(page,), use_container_width=True)


def apply_theme():
    dark = st.session_state.get("ui_appearance", "Light") == "Dark"
    palette = (
        "--bg:#151d2a;--surface:#202b3b;--sidebar:#1b2534;--ink:#e8edf7;"
        "--muted:#acb9cb;--line:#344258;--field:#263449;--soft:#293b67;--accent:#9aaaff;"
        if dark else
        "--bg:#f1f4f9;--surface:#ffffff;--sidebar:#ffffff;--ink:#202c40;"
        "--muted:#63738a;--line:#dfe5ef;--field:#f5f7fb;--soft:#e9edff;--accent:#435ee8;"
    )
    css = """
    <style>
    :root { PALETTE }
    .stApp, [data-testid="stAppViewContainer"] { background:var(--bg); color:var(--ink); }
    [data-testid="stHeader"] { background:transparent; }
    [data-testid="stMainBlockContainer"], .main .block-container {
        max-width:1500px; padding-top:3.8rem; padding-bottom:3rem;
    }
    [data-testid="stSidebar"], [data-testid="stSidebarContent"] { background:var(--sidebar); }
    [data-testid="stSidebar"] { border-right:1px solid var(--line); }
    .st-key-workspace_topbar { background:var(--surface); border:1px solid var(--line);
        border-radius:16px; padding:0.65rem 0.9rem; box-shadow:0 3px 12px #142a4a0a; }
    .st-key-workspace_topbar [data-testid="stWidgetLabel"] p { color:var(--muted); font-size:0.75rem; }
    h1,h2,h3,h4, p, label, [data-testid="stMarkdownContainer"],
    [data-testid="stWidgetLabel"], [data-testid="stCaptionContainer"] { color:var(--ink); }
    [data-testid="stCaptionContainer"] p, .muted { color:var(--muted); }
    [data-testid="stSidebar"] [role="radiogroup"] { gap:0.24rem; }
    [data-testid="stSidebar"] [role="radiogroup"] label {
        width:100%; border-radius:10px; padding:0.52rem 0.65rem; margin:0;
        color:var(--muted); border:1px solid transparent;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:hover { background:var(--field); }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
        background:var(--soft); color:var(--accent); border-color:var(--line); font-weight:650;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label > div:first-child { display:none; }
    [data-testid="stSidebar"] hr, hr { border-color:var(--line); }
    .brand-mark { display:flex; align-items:center; gap:10px; margin:0 0 1.15rem; }
    .brand-logo { width:39px; height:39px; border-radius:12px; display:grid; place-items:center;
        color:white; background:linear-gradient(140deg,#5269f5,#6945d8); font-size:22px; }
    .brand-name { color:var(--ink); font-size:1.18rem; font-weight:750; line-height:1.2; }
    .brand-caption { color:var(--muted); font-size:0.76rem; }
    .user-pill { display:flex; align-items:center; gap:10px; padding:0.45rem 0.7rem;
        border:1px solid var(--line); background:var(--surface); border-radius:12px; }
    .avatar { width:35px; height:35px; flex:none; border-radius:50%; display:grid; place-items:center;
        background:var(--soft); color:var(--accent); font-weight:750; }
    .user-name { font-weight:700; color:var(--ink); font-size:0.9rem; }
    .user-role { color:var(--muted); font-size:0.75rem; }
    .workspace-banner, .hero { background:linear-gradient(115deg,#344bc8 0%,#4b5fe9 56%,#7453d6 100%);
        color:white; border-radius:20px; padding:1.55rem 1.8rem; margin:0.65rem 0 1.4rem;
        box-shadow:0 8px 22px #344bc826; }
    .workspace-banner h1, .hero h1 { color:white; font-size:2rem; margin:0.15rem 0; line-height:1.2; }
    .workspace-banner p, .hero p { color:#e4e9ff; margin:0.35rem 0 0; }
    .banner-eyebrow { color:#dbe2ff; font-size:0.7rem; font-weight:700; letter-spacing:0.15em; }
    .shortcut-tile { min-height:105px; background:var(--surface); border:1px solid var(--line);
        border-radius:15px; padding:1rem; display:flex; flex-direction:column; gap:0.55rem;
        color:var(--ink); box-shadow:0 3px 12px #142a4a0a; }
    .shortcut-icon { display:grid; place-items:center; width:34px; height:34px; border-radius:10px;
        background:var(--soft); color:var(--accent); font-size:1.2rem; flex:none; }
    .summary-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:0.9rem; margin:0.25rem 0 1.2rem; }
    .summary-card { display:flex; align-items:center; gap:0.8rem; background:var(--surface);
        border:1px solid var(--line); border-radius:15px; padding:0.95rem 1rem; }
    .summary-label { color:var(--muted); font-size:0.78rem; }
    .summary-value { color:var(--ink); font-weight:700; font-size:1.05rem; overflow-wrap:anywhere; }
    @media (max-width:750px) { .summary-grid { grid-template-columns:1fr; } }
    [data-testid="stForm"], [data-testid="stExpander"], [data-testid="stDataFrame"],
    [data-testid="stChatMessage"] { background:var(--surface); border:1px solid var(--line); border-radius:14px; }
    [data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div {
        background:var(--field); color:var(--ink); border-color:var(--line); border-radius:10px;
    }
    input, textarea, [data-baseweb="select"] * { color:var(--ink); }
    [data-baseweb="popover"] [role="listbox"], [data-baseweb="menu"] { background:var(--surface); color:var(--ink); }
    [data-baseweb="menu"] li { color:var(--ink); }
    [data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-primary"] {
        border-radius:10px; font-weight:600;
    }
    [data-testid="stBaseButton-primary"] { background:#435ee8; border-color:#435ee8; color:white; }
    [data-testid="stBaseButton-secondary"] { background:var(--surface); border-color:var(--line); color:var(--ink); }
    [data-testid="stAlert"] { border-radius:12px; }
    </style>
    """
    st.markdown(css.replace("PALETTE", palette), unsafe_allow_html=True)
