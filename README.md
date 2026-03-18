# Career & Doc Copilot 🚀

A dual-purpose AI assistant built with Python, Streamlit, and LangChain. Chat with your PDFs or get resume feedback.

## Features

- **DocuChat** - Upload any PDF and ask questions about its content
- **CareerCopilot** - Upload a resume, paste a job description, get feedback and cover letters
- **Local-first** - Run entirely locally with Ollama, or use cloud APIs

## Quick Start

```bash
cd career-doc-copilot
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
# or: venv\Scripts\activate  # Windows
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

## LLM Providers

Switch between providers via the sidebar dropdown:

- **Open Code Zen (Claude)** - Cloud fallback (requires API key)
- **Ollama (Local)** - Run models locally (requires `ollama serve`)

### Using Ollama

```bash
# Install Ollama: https://ollama.ai
ollama serve
ollama pull llama3.2  # or any model you want to use
```

### API Keys (Optional)

Create a `.env` file with:

```
OPEN_CODE_ZEN_API_KEY=your_key_here
GOOGLE_API_KEY=your_key_here  # for embeddings (optional, local fallback available)
```

## Project Structure

```
career-doc-copilot/
├── app.py                    # Main entry point
├── components/
│   ├── doc_chat.py           # DocuChat (PDF RAG)
│   └── resume_analyzer.py    # CareerCopilot
├── utils/
│   ├── llm_factory.py        # LLM provider setup
│   ├── pdf_handler.py       # PDF text extraction
│   └── prompts.py           # System prompts
├── .env                      # Your config (not in git)
├── .env.example              # Template
└── requirements.txt
```

## Tech Stack

- Streamlit (UI)
- LangChain (AI orchestration)
- ChromaDB (Vector store, local)
- Ollama / Open Code Zen (LLM providers)
- Google Gemini / HuggingFace (Embeddings)

---

## Learning Purpose

This project was built as a hands-on learning exercise to understand the fundamentals of building AI-powered applications with LLMs and vector databases.

### What Was Learned

1. **RAG (Retrieval Augmented Generation)**
   - How to ingest PDFs, chunk text, and store embeddings in a vector database
   - Building a retrieval chain that fetches relevant context before generation

2. **LLM Integration**
   - Connecting to different LLM providers (OpenAI-compatible APIs, Ollama)
   - Using LangChain's `ChatModel` interface with fallbacks

3. **Embeddings & Vector Stores**
   - Using Google Gemini embeddings vs. local HuggingFace embeddings
   - ChromaDB for local, persistent vector storage

4. **Streamlit for AI Apps**
   - Building interactive UIs with chat interfaces, file uploaders, and session state
   - Managing app lifecycle and re-runs

### Key Takeaways

- Local-first AI apps are viable with Ollama - no API costs, fully offline
- Fallback chains make apps more robust (cloud when local fails)
- The same pattern (embed → store → retrieve → generate) applies to many AI apps