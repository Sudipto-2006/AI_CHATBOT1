import streamlit as st

# --------------------------------------------------
# Page Configuration
# --------------------------------------------------

st.set_page_config(
    page_title="AI Chatbot",
    page_icon="🤖",
    layout="wide"
)

# --------------------------------------------------
# Custom CSS
# --------------------------------------------------

st.markdown("""
<style>

.main {
    background-color: #F7F9FC;
}

h1 {
    text-align:center;
}

.user-msg{
    background:#DCF8C6;
    padding:12px;
    border-radius:10px;
    margin:8px 0;
}

.bot-msg{
    background:#EEEEEE;
    padding:12px;
    border-radius:10px;
    margin:8px 0;
}

</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# Sidebar
# --------------------------------------------------

with st.sidebar:

    st.title("🤖 AI Chatbot")

    st.markdown("---")

    if st.button("🆕 New Chat"):
        st.session_state.messages = []

    if st.button("🗑 Clear Chat"):
        st.session_state.messages = []

    st.markdown("---")

    temperature = st.slider(
        "Temperature",
        0.0,
        1.0,
        0.7
    )

    st.selectbox(
        "Model",
        [
            "Gemini 2.5 Flash",
            "Gemini 2.5 Pro"
        ]
    )

    st.markdown("---")

    st.info(
        "This chatbot will use Google Gemini in the next phase."
    )

# --------------------------------------------------
# Main Title
# --------------------------------------------------

st.title("🤖 AI Chatbot Using LLM")

st.caption("Medium Level GenAI Project")

st.markdown("---")

# --------------------------------------------------
# Initialize Chat History
# --------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

# --------------------------------------------------
# Display Chat History
# --------------------------------------------------

for message in st.session_state.messages:

    if message["role"] == "user":
        with st.chat_message("user"):
            st.write(message["content"])

    else:
        with st.chat_message("assistant"):
            st.write(message["content"])

# --------------------------------------------------
# Chat Input
# --------------------------------------------------

prompt = st.chat_input("Type your message here...")

if prompt:

    # Save User Message
    st.session_state.messages.append(
        {
            "role": "user",
            "content": prompt
        }
    )

    # Display User Message
    with st.chat_message("user"):
        st.write(prompt)

    # Dummy Response
    response = (
        "Hello! 👋\n\n"
        "I received your message:\n\n"
        f"**{prompt}**\n\n"
        "In the next phase, I will respond using Google's Gemini AI."
    )

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": response
        }
    )

    with st.chat_message("assistant"):
        st.write(response)