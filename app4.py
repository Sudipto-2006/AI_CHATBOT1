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
st.markdown("""
<style>
    * {
        margin: 0;
        padding: 0;
    }
    
    /* Main background and colors */
    body, [data-testid="stAppViewContainer"] {
        background: linear-gradient(135deg, rgba(15, 12, 41, 0.85), rgba(48, 43, 99, 0.85), rgba(36, 36, 62, 0.85)),
                    url('https://images.unsplash.com/photo-1639762681033-6461f9d04537?w=1600&q=80');
        background-size: cover;
        background-attachment: fixed;
        background-position: center;
        color: #e0e0e0;
    }
    
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, rgba(26, 26, 46, 0.95), rgba(22, 33, 62, 0.95));
        border-right: 2px solid #00d4ff;
        backdrop-filter: blur(10px);
    }
    
    /* Typography */
    h1, h2, h3 {
        color: #00d4ff;
        font-weight: 700;
        text-shadow: 0 0 10px rgba(0, 212, 255, 0.5);
    }
    
    /* Buttons */
    .stButton > button {
        background: linear-gradient(90deg, #00d4ff, #0099cc);
        color: #000;
        font-weight: 600;
        border: none;
        border-radius: 8px;
        padding: 10px 20px;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(0, 212, 255, 0.3);
    }
    
    .stButton > button:hover {
        background: linear-gradient(90deg, #0099cc, #00d4ff);
        box-shadow: 0 6px 20px rgba(0, 212, 255, 0.5);
        transform: translateY(-2px);
    }
    
    /* Input fields */
    .stTextInput > div > div > input,
    .stSelectbox > div > div > select,
    .stNumberInput > div > div > input {
        background-color: #1a1a2e;
        color: #00d4ff;
        border: 2px solid #00d4ff;
        border-radius: 8px;
        padding: 10px;
    }
    
    .stTextInput > div > div > input::placeholder,
    .stSelectbox > div > div > select::placeholder {
        color: #666;
    }
    
    /* Chat messages */
    [data-testid="chatMessage"] {
        border-radius: 12px;
        padding: 15px;
        margin-bottom: 10px;
        backdrop-filter: blur(10px);
    }
    
    /* User message */
    [data-testid="chatMessage"] [data-testid="stChatMessageContent"] {
        background: rgba(0, 212, 255, 0.1);
        border-left: 4px solid #00d4ff;
        border-radius: 8px;
        padding: 12px;
    }
    
    /* Assistant message styling */
    [data-testid="chatMessage"] {
        background: rgba(0, 212, 255, 0.05);
    }
    
    /* Tabs */
    [data-testid="stTabs"] [aria-selected="true"] {
        color: #00d4ff;
        border-bottom: 3px solid #00d4ff;
    }
    
    [data-testid="stTabs"] [aria-selected="false"] {
        color: #888;
    }
    
    /* Metrics */
    [data-testid="stMetricContainer"] {
        background: linear-gradient(135deg, rgba(0, 212, 255, 0.1), rgba(0, 100, 200, 0.1));
        border: 1px solid #00d4ff;
        border-radius: 10px;
        padding: 15px;
        backdrop-filter: blur(10px);
    }
    
    /* Toggle switches */
    .stToggle > div > div > label {
        color: #e0e0e0;
    }
    
    /* Info boxes */
    [data-testid="stAlert"] {
        background: rgba(0, 212, 255, 0.1);
        border-left: 4px solid #00d4ff;
        border-radius: 8px;
    }
    
    /* Error boxes */
    [data-testid="stAlert"][role="alert"] {
        background: rgba(255, 100, 100, 0.1);
        border-left: 4px solid #ff6464;
    }
    
    /* Dataframe styling */
    [data-testid="stDataFrame"] {
        background-color: #1a1a2e;
        border: 1px solid #00d4ff;
        border-radius: 8px;
    }
    
    /* Sidebar elements */
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: #00d4ff;
        margin-top: 20px;
        padding-bottom: 10px;
        border-bottom: 2px solid #00d4ff;
    }
    
    /* File uploader */
    [data-testid="stFileUploaderDropzone"] {
        border: 2px dashed #00d4ff;
        border-radius: 8px;
        background-color: rgba(0, 212, 255, 0.05);
    }
    
    /* Spinner */
    [data-testid="stSpinner"] > div {
        border-top-color: #00d4ff;
    }
    
    /* Download button */
    [data-testid="stDownloadButton"] > button {
        background: linear-gradient(90deg, #00d4ff, #0099cc);
        color: #000;
        font-weight: 600;
        border-radius: 8px;
        box-shadow: 0 4px 15px rgba(0, 212, 255, 0.3);
    }
    
    /* Divider */
    hr {
        border: none;
        height: 1px;
        background: linear-gradient(90deg, transparent, #00d4ff, transparent);
        margin: 20px 0;
    }
    
    /* Scrollbar */
    ::-webkit-scrollbar {
        width: 8px;
    }
    
    ::-webkit-scrollbar-track {
        background: #1a1a2e;
    }
    
    ::-webkit-scrollbar-thumb {
        background: #00d4ff;
        border-radius: 4px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: #0099cc;
    }
</style>
""", unsafe_allow_html=True)

# Initialize SQLite for persistent chat history
conn = sqlite3.connect("chat_history.db", check_same_thread=False)
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS messages 
             (id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT, content TEXT, timestamp DATETIME, tokens_used INTEGER DEFAULT 0)''')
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
    st.markdown("## ⚙️ AI Command Center")
    st.markdown("---")
    api_key = st.text_input("🔑 Groq API Key", type="password", placeholder="Enter your API key")
    
    st.markdown("### 🧠 Model Selection")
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
    st.markdown("# ⚡ The Ultimate Groq Chatbot")
    st.markdown("---")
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
    st.markdown("# 📊 Advanced Analytics Dashboard")
    st.markdown("---")
    df = pd.read_sql_query("SELECT * FROM messages", conn)
    
    if not df.empty:
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df['word_count'] = df['content'].apply(lambda x: len(str(x).split()))
        
        # Top Level Metrics
        st.markdown("### 📈 Key Metrics")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Messages", len(df), delta="💬")
        col2.metric("User Queries", len(df[df['role'] == 'user']), delta="👤")
        col3.metric("Est. Tokens Used", df['tokens_used'].sum(), delta="🎯")
        col4.metric("Total Words", df['word_count'].sum(), delta="📝")
        
        # Interactive Plotly Charts
        st.markdown("### 📈 Activity Over Time")
        activity_data = df.groupby([df['timestamp'].dt.date, 'role']).size().reset_index(name='count')
        fig = px.line(activity_data, x='timestamp', y='count', color='role', markers=True, 
                      title="Messages per Day",
                      color_discrete_map={"user": "#00d4ff", "assistant": "#ff6b9d"},
                      template="plotly_dark")
        fig.update_layout(hovermode='x unified', xaxis_title="Date", yaxis_title="Message Count")
        st.plotly_chart(fig, use_container_width=True)
        
        # Export Data
        st.markdown("### 💾 Export Raw Data")
        col1, col2 = st.columns(2)
        with col1:
            csv = df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download Analytics as CSV",
                data=csv,
                file_name='ai_analytics.csv',
                mime='text/csv',
            )
        with col2:
            st.info("📊 Your analytics data is ready for download and further analysis!")
        
        st.markdown("---")
        st.markdown("### 📋 Message History")
        st.dataframe(df, use_container_width=True)
    else:
        st.info("🚀 Start chatting to generate interactive analytics!")