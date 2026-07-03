# ⚡ Ultimate Groq AI Assistant

A powerful, multimodal AI chatbot built with Streamlit and Groq. This application features Document Chat (RAG), Image Analysis (Vision), Web Search, Multilingual Voice capabilities (STT & TTS), and an Analytics Dashboard.

## 🌟 Key Features

*   **Blazing Fast LLMs:** Powered by Groq's API, supporting models like Llama 3.3 (70B), Llama 3.1 (8B), and Qwen 2.5 (32B).
*   **Multimodal Vision:** Upload images and analyze them using the `meta-llama/llama-4-scout-17b-16e-instruct` model.
*   **Document Chat (RAG):** Upload `.pdf`, `.docx`, or `.txt` files and ask the AI questions directly about your documents.
*   **Real-Time Web Search:** Toggle web search to allow the AI to pull up-to-date information via DuckDuckGo.
*   **Voice In & Voice Out:** 
    *   **Speech-to-Text:** Record your voice directly in the browser; transcribed via Groq's Whisper API.
    *   **Text-to-Speech:** Hear AI responses spoken aloud using gTTS.
*   **Global Multi-Language Support:** Full pipeline support (Prompting, STT, and TTS) for English, Spanish, French, German, Hindi, Bengali, Japanese, and Arabic.
*   **Analytics Dashboard:** Built-in SQLite database tracks your chat history and visualizes data (message counts, word usage, daily activity) using Pandas.

## 🛠️ Prerequisites

*   Python 3.8+
*   A [Groq API Key](https://console.groq.com/) (Required to run the models and Whisper transcription).

## 🚀 Installation

**1. Clone the repository**
```bash
git clone [https://github.com/yourusername/ultimate-groq-ai.git](https://github.com/yourusername/ultimate-groq-ai.git)
cd ultimate-groq-ai
