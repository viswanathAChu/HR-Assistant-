import streamlit as st
import requests

# ----------------------------------
# 1. Page Configuration
# ----------------------------------

st.set_page_config(
    page_title="AI HR Assistant",
    page_icon="🤖",
    layout="wide"
)

# ----------------------------------
# 2. Backend Configuration
# ----------------------------------

API_URL = "http://127.0.0.1:8000/chat"
DOCUMENT_UPLOAD_URL = "http://127.0.0.1:8000/documents/upload"

# ----------------------------------
# 3. Custom CSS
# ----------------------------------

st.markdown("""
<style>

.main {
    background-color: #f5f7fb;
}

.title {
    font-size: 35px;
    font-weight: bold;
    color: #1f3c88;
}

.subtitle {
    font-size: 16px;
    color: #666666;
}

.stChatMessage {
    border-radius: 12px;
}

</style>
""", unsafe_allow_html=True)

# ----------------------------------
# 4. Application Header
# ----------------------------------

st.markdown(
    '<div class="title">🤖 AI HR Assistant</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Your intelligent assistant for HR-related queries.'
    '</div>',
    unsafe_allow_html=True
)

st.divider()

# ----------------------------------
# 5. Sidebar
# ----------------------------------

with st.sidebar:
    st.title("HR Assistant")
    st.write("Your AI-powered HR support system.")
    st.divider()
    st.subheader("Features")
    st.write("📋 HR Policy Information")
    st.write("🏖️ Leave Management")
    st.write("🕒 Attendance Information")
    st.write("💰 Payroll Queries")
    st.write("👥 Employee Support")
    st.divider()

    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.caption("AI HR Assistant | Version 1.0")

# ----------------------------------
# 6. Chat and document tabs
# ----------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

chat_tab, documents_tab = st.tabs(["💬 Chat", "📚 Upload documents"])

with chat_tab:
    if not st.session_state.messages:
        st.info(
            "Hello! 👋 Welcome to the AI HR Assistant. "
            "Ask me anything about HR policies, "
            "leave, attendance, payroll or employee procedures."
        )

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    user_input = st.chat_input("Ask your HR-related question...")

    if user_input:
        with st.chat_message("user"):
            st.markdown(user_input)

        st.session_state.messages.append({
            "role": "user",
            "content": user_input
        })

        with st.chat_message("assistant"):
            with st.spinner("HR Assistant is thinking..."):
                try:
                    response = requests.post(
                        API_URL,
                        json={"message": user_input},
                        timeout=60
                    )
                    response.raise_for_status()
                    result = response.json()
                    assistant_response = result["response"]

                except requests.exceptions.ConnectionError:
                    assistant_response = (
                        "Unable to connect to the backend. "
                        "Please make sure FastAPI is running."
                    )

                except requests.exceptions.Timeout:
                    assistant_response = (
                        "The request timed out. Please try again."
                    )

                except requests.exceptions.RequestException as error:
                    assistant_response = f"An API error occurred: {error}"

                except (ValueError, KeyError):
                    assistant_response = (
                        "The backend returned an invalid response."
                    )

            st.markdown(assistant_response)

        st.session_state.messages.append({
            "role": "assistant",
            "content": assistant_response
        })

with documents_tab:
    st.subheader("Add documents to the HR knowledge base")
    st.write(
        "Upload PDF or TXT files. The assistant will retrieve relevant passages "
        "from these files when answering your questions."
    )
    st.caption(
        "Uploaded text is kept in the FastAPI process memory and is cleared "
        "when that process restarts. Scanned PDFs without selectable text are not supported."
    )

    uploaded_files = st.file_uploader(
        "Choose PDF or TXT documents",
        type=["pdf", "txt"],
        accept_multiple_files=True,
        key="hr_documents"
    )

    if st.button(
        "Add documents to knowledge base",
        type="primary",
        disabled=not uploaded_files,
        key="upload_hr_documents"
    ):
        for uploaded_file in uploaded_files:
            try:
                response = requests.post(
                    DOCUMENT_UPLOAD_URL,
                    files={
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            uploaded_file.type or "application/octet-stream"
                        )
                    },
                    timeout=120
                )
                response.raise_for_status()
                result = response.json()
                st.success(
                    f"Added {result['filename']} "
                    f"({result['chunks_added']} text chunks)."
                )

            except requests.exceptions.ConnectionError:
                st.error(
                    "Unable to reach FastAPI. Start the backend, then try again."
                )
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
                st.error(
                    f"Could not upload {uploaded_file.name}: "
                    f"{detail or error}"
                )

            except (ValueError, KeyError):
                st.error(
                    f"The backend returned an invalid response for "
                    f"{uploaded_file.name}."
                )
