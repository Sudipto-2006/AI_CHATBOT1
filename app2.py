import streamlit as st
import sqlite3
import pandas as pd
import json
import base64
from datetime import datetime
from io import BytesIO

# Third-party integrations
from groq import Groq
from PyPDF2 import PdfReader
from docx import Document
from duckduckgo_search import DDGS
from gtts import gTTS
from audio_recorder_streamlit import audio_recorder

# --------------------------------------------------
# Supported Languages Mapping (ISO-639-1 codes)
# --------------------------------------------------
SUPPORTED_LANGUAGES = {
    "English": "en",
    "Spanish": "es",
    "French": "fr",
    "German": "de",
    "Hindi": "hi",
    "Bengali": "bn",
    "Japanese": "ja",
    "Arabic": "ar"
}

# --------------------------------------------------
# Page & Database Setup
# --------------------------------------------------
st.set_page_config(page_title="Ultimate Groq AI", page_icon="⚡", layout="wide")

# Initialize SQLite for persistent chat history
conn = sqlite3.connect("chat_history.db", check_same_thread=False)
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS messages 
             (id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT, content TEXT, timestamp DATETIME)''')
conn.commit()

# --------------------------------------------------
# Utility Functions
# --------------------------------------------------
def save_message(role, content):
    """Save message to SQLite DB."""
    c.execute("INSERT INTO messages (role, content, timestamp) VALUES (?, ?, ?)", 
              (role, content, datetime.now()))
    conn.commit()

def load_history():
    """Load chat history from SQLite DB."""
    return pd.read_sql_query("SELECT role, content FROM messages ORDER BY id ASC", conn).to_dict('records')

def extract_text_from_file(uploaded_file):
    """Parse text from TXT, PDF, or DOCX for RAG."""
    text = ""
    if uploaded_file.name.endswith(".txt"):
        text = uploaded_file.getvalue().decode("utf-8")
    elif uploaded_file.name.endswith(".pdf"):
        pdf = PdfReader(uploaded_file)
        for page in pdf.pages:
            text += page.extract_text() + "\n"
    elif uploaded_file.name.endswith(".docx"):
        doc = Document(uploaded_file)
        for para in doc.paragraphs:
            text += para.text + "\n"
    return text

def web_search(query):
    """Perform a web search using DuckDuckGo."""
    with DDGS() as ddgs:
        results = [r for r in ddgs.text(query, max_results=3)]
    return "\n".join([f"Source: {res['href']}\nInfo: {res['body']}" for res in results])

def text_to_speech(text, lang_code='en'):
    """Convert text to speech using gTTS with language support."""
    tts = gTTS(text=text, lang=lang_code)
    fp = BytesIO()
    tts.write_to_fp(fp)
    return fp.getvalue()

# --------------------------------------------------
# Sidebar Settings
# --------------------------------------------------
with st.sidebar:
    st.title("⚙️ AI Command Center")
    api_key = st.text_input("🔑 Groq API Key", type="password")
    
    st.subheader("Model Selection")
    # Standard text models and the Scout model for vision capabilities
    selected_model = st.selectbox("🧠 Primary Model", [
        "llama-3.3-70b-versatile",
        "llama-3.1-8b-instant",
        "qwen-2.5-32b",
        "meta-llama/llama-4-scout-17b-16e-instruct" # Vision capable model
    ])
    
    st.subheader("Language Settings")
    selected_lang_name = st.selectbox("🌐 Select Language", list(SUPPORTED_LANGUAGES.keys()))
    selected_lang_code = SUPPORTED_LANGUAGES[selected_lang_name]

    st.subheader("Advanced Features")
    enable_search = st.toggle("🌐 Enable Web Search")
    enable_tts = st.toggle("🔊 Enable Audio Responses (TTS)")
    
    st.markdown("---")
    uploaded_doc = st.file_uploader("📄 Upload Docs (RAG)", type=["txt", "pdf", "docx"])
    uploaded_image = st.file_uploader("📷 Upload Image (Vision)", type=["jpg", "png", "jpeg"])
    
    if st.button("🗑️ Clear Database History"):
        c.execute("DELETE FROM messages")
        conn.commit()
        st.session_state.messages = []
        st.success("History wiped!")

# Load session state from DB if empty
if "messages" not in st.session_state or not st.session_state.messages:
    st.session_state.messages = load_history()

# --------------------------------------------------
# Main UI Layout
# --------------------------------------------------
tab_chat, tab_dashboard = st.tabs(["💬 Chat Interface", "📊 Analytics Dashboard"])

with tab_chat:
    st.title("⚡ The Ultimate Groq Chatbot")
    
    # Render chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
            
    # Input Area (Text + Voice)
    col1, col2 = st.columns([8, 1])
    with col1:
        prompt = st.chat_input("Message the AI...")
    with col2:
        audio_bytes = audio_recorder(text="", icon_size="2x")

    # If voice is recorded, transcribe it using Groq Whisper with the selected language
    if audio_bytes and api_key:
        client = Groq(api_key=api_key)
        # Create an in-memory file for the API
        audio_file = BytesIO(audio_bytes)
        audio_file.name = "audio.wav"
        with st.spinner("Transcribing..."):
            transcription = client.audio.transcriptions.create(
                file=(audio_file.name, audio_file.read()),
                model="whisper-large-v3-turbo",
                language=selected_lang_code  # Force Whisper to use the chosen language
            )
            prompt = transcription.text

    # Process Input
    if prompt and api_key:
        client = Groq(api_key=api_key)
        
        # Display User Message
        with st.chat_message("user"):
            st.write(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})
        save_message("user", prompt)

        # Context Building (RAG & Web Search)
        context = ""
        if uploaded_doc:
            doc_text = extract_text_from_file(uploaded_doc)
            context += f"\n\n[Document Context]: {doc_text[:3000]}" # Truncated for safety
            
        if enable_search:
            with st.spinner("Searching the web..."):
                search_results = web_search(prompt)
                context += f"\n\n[Web Search Results]: {search_results}"

        # Combine Prompt with Context and Language Instruction
        final_prompt = prompt
        
        if context:
            final_prompt = f"User Question: {prompt}\n\nUse the following context to answer:\n{context}"
        
        # Inject the language requirement into the prompt payload
        lang_instruction = f"IMPORTANT: Please provide your entire response in {selected_lang_name}."
        final_prompt = f"{lang_instruction}\n\n{final_prompt}"

        # Vision Setup (if image is uploaded)
        api_messages = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages[:-1]]
        
        if uploaded_image and selected_model == "meta-llama/llama-4-scout-17b-16e-instruct":
            base64_image = base64.b64encode(uploaded_image.getvalue()).decode('utf-8')
            api_messages.append({
                "role": "user",
                "content": [
                    {"type": "text", "text": final_prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                ]
            })
        else:
            api_messages.append({"role": "user", "content": final_prompt})

        # Fetch AI Response
        with st.chat_message("assistant"):
            try:
                stream = client.chat.completions.create(
                    model=selected_model,
                    messages=api_messages,
                    stream=True
                )
                
                response_text = ""
                placeholder = st.empty()
                for chunk in stream:
                    if chunk.choices[0].delta.content:
                        response_text += chunk.choices[0].delta.content
                        placeholder.markdown(response_text + "▌")
                placeholder.markdown(response_text)
                
                st.session_state.messages.append({"role": "assistant", "content": response_text})
                save_message("assistant", response_text)
                
                # Generate Audio if TTS is enabled (using the selected language code)
                if enable_tts:
                    audio_data = text_to_speech(response_text, lang_code=selected_lang_code)
                    st.audio(audio_data, format="audio/mp3")
                    
            except Exception as e:
                st.error(f"Error: {e}")

# --------------------------------------------------
# Enhanced Analytics Dashboard
# --------------------------------------------------
with tab_dashboard:
    st.title("📊 Chat Analytics")
    df = pd.read_sql_query("SELECT * FROM messages", conn)
    
    if not df.empty:
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df['word_count'] = df['content'].apply(lambda x: len(str(x).split()))
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Messages", len(df))
        col2.metric("User Queries", len(df[df['role'] == 'user']))
        col3.metric("Total Words Processed", df['word_count'].sum())
        
        st.subheader("Message Activity Over Time")
        activity_data = df.groupby([df['timestamp'].dt.date, 'role']).size().unstack(fill_value=0)
        st.line_chart(activity_data)
        
        st.subheader("Raw Database View")
        st.dataframe(df)
    else:
        st.info("Start chatting to generate analytics data!")

with tab_dashboard:
    st.title("📊 Chat Analytics")
    df = pd.read_sql_query("SELECT * FROM messages", conn)
    
    if not df.empty:
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df['word_count'] = df['content'].apply(lambda x: len(str(x).split()))
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Messages", len(df))
        col2.metric("User Queries", len(df[df['role'] == 'user']))
        col3.metric("Total Words Processed", df['word_count'].sum())
        
        st.subheader("Message Activity Over Time")
        activity_data = df.groupby([df['timestamp'].dt.date, 'role']).size().unstack(fill_value=0)
        st.line_chart(activity_data)
        
        st.subheader("Raw Database View")
        st.dataframe(df)
    else:
        st.info("Start chatting to generate analytics data!")