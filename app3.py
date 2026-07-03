import streamlit as st
import sqlite3
import pandas as pd
import json
import base64
from datetime import datetime
from io import BytesIO
import wikipedia
import plotly.express as px

# Third-party integrations
from groq import Groq
from PyPDF2 import PdfReader
from docx import Document
from duckduckgo_search import DDGS
from gtts import gTTS
from audio_recorder_streamlit import audio_recorder

# --------------------------------------------------
# Supported Languages Mapping (Expanded)
# --------------------------------------------------
SUPPORTED_LANGUAGES = {
    "English": "en", "Spanish": "es", "French": "fr", "German": "de",
    "Hindi": "hi", "Bengali": "bn", "Japanese": "ja", "Arabic": "ar",
    "Mandarin": "zh-cn", "Russian": "ru", "Portuguese": "pt", "Italian": "it"
}

# --------------------------------------------------
# Page & Database Setup
# --------------------------------------------------
st.set_page_config(page_title="Ultimate Groq AI", page_icon="⚡", layout="wide")

# Custom CSS Styling
def inject_css():
    st.markdown(
        """
        <style>
            :root {
                color-scheme: dark;
                font-family: 'Inter', sans-serif;
            }
            body, .stApp {
                background: #020617;
                color: #e2e8f0;
            }
            .block-container,
            .css-1d391kg,
            .css-18e3th9 {
                background: rgba(15, 23, 42, 0.95) !important;
                border: 1px solid rgba(148, 163, 184, 0.18);
                border-radius: 24px !important;
                padding: 1.5rem !important;
                box-shadow: 0 24px 60px rgba(15, 23, 42, 0.25);
            }
            div[data-testid="stSidebar"] {
                background: rgba(10, 20, 40, 0.98) !important;
                border-right: 1px solid rgba(148, 163, 184, 0.12);
            }
            h1, h2, h3, h4, h5, h6 {
                color: #f8fafc !important;
            }
            .stButton>button,
            .stDownloadButton>button,
            button[kind="primary"] {
                background-color: #0284c7 !important;
                color: #f8fafc !important;
                border: none !important;
                border-radius: 16px !important;
                padding: 0.85rem 1.2rem !important;
                transition: transform 0.2s ease, background-color 0.2s ease !important;
            }
            .stButton>button:hover,
            .stDownloadButton>button:hover,
            button[kind="primary"]:hover {
                background-color: #0ea5e9 !important;
                transform: translateY(-1px) !important;
            }
            .stMetric {
                background: rgba(15, 23, 42, 0.85) !important;
                border-radius: 20px !important;
                padding: 1rem !important;
            }
            .stMarkdown {
                color: #e2e8f0 !important;
            }
            .stTextInput > div > input,
            .stTextInput > div > textarea,
            .stSelectbox > div > div > div,
            .stToggle > div > div {
                background: rgba(30, 41, 59, 0.92) !important;
                color: #e2e8f0 !important;
                border-radius: 14px !important;
                border: 1px solid rgba(148, 163, 184, 0.18) !important;
            }
            .css-1mq8g7s,
            .css-1p7iugi,
            .css-1m8p8d5 {
                background: rgba(15, 23, 42, 0.88) !important;
                border-radius: 18px !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

inject_css()

# Initialize SQLite for persistent chat history
conn = sqlite3.connect("chat_history.db", check_same_thread=False)
c = conn.cursor()

c.execute('''CREATE TABLE IF NOT EXISTS messages 
             (id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT, content TEXT, timestamp DATETIME, tokens_used INTEGER DEFAULT 0)''')
try:
    c.execute("ALTER TABLE messages ADD COLUMN tokens_used INTEGER DEFAULT 0")
except sqlite3.OperationalError:
    # Column already exists or table schema is already up to date
    pass
conn.commit()

# --------------------------------------------------
# Utility Functions
# --------------------------------------------------
def save_message(role, content, tokens=0):
    c.execute("INSERT INTO messages (role, content, timestamp, tokens_used) VALUES (?, ?, ?, ?)", 
              (role, content, datetime.now(), tokens))
    conn.commit()

def load_history():
    return pd.read_sql_query("SELECT role, content FROM messages ORDER BY id ASC", conn).to_dict('records')

def extract_text_from_file(uploaded_files):
    text = ""
    for uploaded_file in uploaded_files:
        if uploaded_file.name.endswith(".txt"):
            text += uploaded_file.getvalue().decode("utf-8") + "\n"
        elif uploaded_file.name.endswith(".pdf"):
            pdf = PdfReader(uploaded_file)
            for page in pdf.pages:
                text += (page.extract_text() or "") + "\n"
        elif uploaded_file.name.endswith(".docx"):
            doc = Document(uploaded_file)
            for para in doc.paragraphs:
                text += para.text + "\n"
    return text

def web_search(query):
    try:
        with DDGS() as ddgs:
            results = [r for r in ddgs.text(query, max_results=3)]
        return "\n".join([f"Source: {res['href']}\nInfo: {res['body']}" for res in results])
    except Exception as e:
        return f"Web search failed: {e}"

def wiki_search(query):
    try:
        return wikipedia.summary(query, sentences=3)
    except Exception as e:
        return f"Wikipedia search failed: {e}"

def text_to_speech(text, lang_code='en'):
    tts = gTTS(text=text, lang=lang_code)
    fp = BytesIO()
    tts.write_to_fp(fp)
    return fp.getvalue()

def export_chat_to_markdown(messages):
    md_content = "# Chat History\n\n"
    for msg in messages:
        role = "🤖 AI" if msg["role"] == "assistant" else "👤 You"
        md_content += f"### {role}\n{msg['content']}\n\n---\n\n"
    return md_content

# --------------------------------------------------
# Sidebar Settings & Tools
# --------------------------------------------------
with st.sidebar:
    st.title("⚙️ AI Command Center")
    api_key = st.text_input("🔑 Groq API Key", type="password")
    
    st.subheader("🧠 Model Selection")
    selected_model = st.selectbox("Primary Model", [
        "llama-3.3-70b-versatile",
        "llama-3.1-8b-instant",
        "qwen-2.5-32b",
        "meta-llama/llama-4-scout-17b-16e-instruct" # Vision capable
    ])
    
    st.subheader("🌐 Capabilities")
    selected_lang_name = st.selectbox("Output Language", list(SUPPORTED_LANGUAGES.keys()))
    selected_lang_code = SUPPORTED_LANGUAGES[selected_lang_name]

    enable_search = st.toggle("🌐 Enable Web Search (DuckDuckGo)")
    enable_wiki = st.toggle("📚 Enable Wikipedia")
    enable_tts = st.toggle("🔊 Enable Audio Responses (TTS)")
    
    st.markdown("---")
    st.subheader("📁 File Management")
    uploaded_docs = st.file_uploader("📄 Upload Docs (RAG)", type=["txt", "pdf", "docx"], accept_multiple_files=True)
    uploaded_image = st.file_uploader("📷 Upload Image (Vision)", type=["jpg", "png", "jpeg"])
    uploaded_audio = st.file_uploader("🎤 Upload Audio (STT)", type=["wav", "mp3", "m4a"])
    
    st.markdown("---")
    if st.session_state.get('messages'):
        md_data = export_chat_to_markdown(st.session_state.messages)
        st.download_button("💾 Download Chat (Markdown)", md_data, file_name="chat_history.md", mime="text/markdown")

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
    
    # Render chat history with Markdown & UI elements
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            
    # Input Area (Text + Voice Mic)
    col1, col2 = st.columns([8, 1])
    with col1:
        prompt = st.chat_input("Message the AI...")
    with col2:
        audio_bytes = audio_recorder(text="", icon_size="2x")

    # Audio Processing (Mic or Upload)
    audio_source = audio_bytes if audio_bytes else (uploaded_audio.getvalue() if uploaded_audio else None)

    if audio_source and api_key and not prompt:
        client = Groq(api_key=api_key)
        audio_file = BytesIO(audio_source)
        audio_file.name = "audio.wav" if audio_bytes else uploaded_audio.name
        with st.spinner("Transcribing..."):
            transcription = client.audio.transcriptions.create(
                file=(audio_file.name, audio_file.read()),
                model="whisper-large-v3-turbo",
                language=selected_lang_code
            )
            prompt = transcription.text

    # Process Input
    if prompt and api_key:
        client = Groq(api_key=api_key)
        
        # Display User Message
        with st.chat_message("user"):
            st.markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})
        save_message("user", prompt)

        # Context Building (RAG, Web, Wiki)
        context = ""
        if uploaded_docs:
            doc_text = extract_text_from_file(uploaded_docs)
            context += f"\n\n[Document Context]: {doc_text[:5000]}" # Increased limit for multi-file
            
        if enable_search:
            with st.spinner("Searching DuckDuckGo..."):
                context += f"\n\n[Web Search Results]: {web_search(prompt)}"
                
        if enable_wiki:
            with st.spinner("Querying Wikipedia..."):
                context += f"\n\n[Wikipedia Info]: {wiki_search(prompt)}"

        # Final Prompt Construction
        final_prompt = prompt
        if context:
            final_prompt = f"User Question: {prompt}\n\nUse the following context to answer:\n{context}"
        
        lang_instruction = f"IMPORTANT: Please provide your entire response in {selected_lang_name}."
        final_prompt = f"{lang_instruction}\n\n{final_prompt}"

        # Vision Setup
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
                
                # Estimate tokens (Rough estimate: 1 word ~ 1.3 tokens)
                estimated_tokens = int(len(response_text.split()) * 1.3)
                
                st.session_state.messages.append({"role": "assistant", "content": response_text})
                save_message("assistant", response_text, tokens=estimated_tokens)
                
                if enable_tts:
                    with st.spinner("Generating Audio..."):
                        audio_data = text_to_speech(response_text, lang_code=selected_lang_code)
                        st.audio(audio_data, format="audio/mp3")
                    
            except Exception as e:
                st.error(f"Error: {e}")

# --------------------------------------------------
# Enhanced Analytics Dashboard
# --------------------------------------------------
with tab_dashboard:
    st.title("📊 Advanced Analytics Dashboard")
    df = pd.read_sql_query("SELECT * FROM messages", conn)
    
    if not df.empty:
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df['word_count'] = df['content'].apply(lambda x: len(str(x).split()))
        
        # Top Level Metrics
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Messages", len(df))
        col2.metric("User Queries", len(df[df['role'] == 'user']))
        col3.metric("Est. Tokens Used", df['tokens_used'].sum())
        col4.metric("Total Words", df['word_count'].sum())
        
        # Interactive Plotly Charts
        st.subheader("📈 Activity Over Time")
        activity_data = df.groupby([df['timestamp'].dt.date, 'role']).size().reset_index(name='count')
        fig = px.line(activity_data, x='timestamp', y='count', color='role', markers=True, title="Messages per Day")
        st.plotly_chart(fig, use_container_width=True)
        
        # Export Data
        st.subheader("💾 Export Raw Data")
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="Download Analytics as CSV",
            data=csv,
            file_name='ai_analytics.csv',
            mime='text/csv',
        )
        
        st.dataframe(df, use_container_width=True)
    else:
        st.info("Start chatting to generate interactive analytics!")