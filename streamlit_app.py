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
# 6. Initialize Chat History
# ----------------------------------

if "messages" not in st.session_state:

    st.session_state.messages = []

# ----------------------------------
# 7. Welcome Message
# ----------------------------------

if not st.session_state.messages:

    st.info(
        "Hello! 👋 Welcome to the AI HR Assistant. "
        "Ask me anything about HR policies, "
        "leave, attendance, payroll or employee procedures."
    )

# ----------------------------------
# 8. Display Previous Messages
# ----------------------------------

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

# ----------------------------------
# 9. User Input
# ----------------------------------

user_input = st.chat_input(
    "Ask your HR-related question..."
)

if user_input:

    # Display user message

    with st.chat_message("user"):

        st.markdown(user_input)

    # Store user message

    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    # ----------------------------------
    # 10. Connect to FastAPI
    # ----------------------------------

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

                assistant_response = (
                    f"An API error occurred: {error}"
                )

            except (ValueError, KeyError):

                assistant_response = (
                    "The backend returned an invalid response."
                )

        st.markdown(assistant_response)

    # ----------------------------------
    # 11. Store Assistant Response
    # ----------------------------------

    st.session_state.messages.append({
        "role": "assistant",
        "content": assistant_response
    })