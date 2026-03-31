# Career & Doc Copilot - Agent Instructions

A dual-purpose AI assistant built with Python, Streamlit, and LangChain.

## Project Overview

This application features two distinct AI "Modes" accessible via sidebar toggle:

1. **DocuChat (RAG Researcher)** - PDF Q&A using ChromaDB vector store + Claude/Gemini
2. **CareerCopilot (Expert Recruiter)** - Resume analysis + cover letter generation

## Commands

```bash
# Setup
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run Streamlit app
streamlit run app.py
streamlit run app.py --server.port 8501

# Run API server (programmatic access)
uvicorn api:app --port 8601
API_PORT=8601 uvicorn api:app --host 0.0.0.0

# Install dependencies
pip install -r requirements.txt
pip freeze > requirements.txt

# Linting (optional)
pip install ruff
ruff check .
ruff check --fix .
```

## Project Structure

```
career-doc-copilot/
├── app.py                    # Main Streamlit entry point
├── api.py                    # FastAPI for programmatic access
├── components/
│   ├── doc_chat.py           # DocuChat UI + RAG chain logic
│   ├── resume_analyzer.py    # CareerCopilot UI + analysis logic
│   └── response_history.py   # Past responses review
├── utils/
│   ├── llm_factory.py        # LLM providers (Zen/Ollama) + embeddings
│   ├── pdf_handler.py        # PDF text extraction + ATS validation
│   ├── prompts.py            # System prompts for AI agents
│   └── storage.py            # SQLite storage for responses
├── .env                      # API keys (not in git)
├── .env.example              # Environment variable template
└── requirements.txt          # Python dependencies
```

## Tech Stack

- **UI:** Streamlit
- **API:** FastAPI (port 8601, configurable via `API_PORT`)
- **AI:** LangChain, Claude 3.5 Sonnet, Gemini, Ollama, MiniMax, Kimi
- **Vector DB:** ChromaDB (local)
- **Embeddings:** Gemini API or HuggingFace (local fallback)
- **PDF Parsing:** pypdf

## Code Style Guidelines

### Python Version
- Target Python 3.11+ (uses modern syntax like `str | None`)

### Imports
- Standard library first, then third-party, then local
- Use absolute imports: `from utils.pdf_handler import ...`
- Group by type with blank lines between groups
```python
import os
import io

import streamlit as st
from pypdf import PdfReader
from langchain_core.prompts import ChatPromptTemplate

from utils.pdf_handler import extract_text_from_pdf
```

### Naming Conventions
- **Functions/variables:** `snake_case` (e.g., `extract_text_from_pdf`)
- **Classes:** `PascalCase` (e.g., `PdfReader`)
- **Constants:** `SCREAMING_SNAKE_CASE` (e.g., `DEFAULT_CHUNK_SIZE`)
- **Private functions:** Leading underscore (e.g., `_helper_function`)

### Type Hints
Use type hints for all function parameters and return types:
```python
def extract_text_from_pdf(file_bytes: bytes) -> str: ...
def get_llm(provider: str = "zen", model_name: str | None = None) -> Any: ...
```

### Docstrings
- Use docstrings for all public functions and classes
- Follow Google style:
```python
def get_embeddings():
    """
    Returns an embeddings instance with automatic fallback:
    - Primary: Google Gemini embeddings (if GOOGLE_API_KEY is set)
    - Fallback: HuggingFace local embeddings (runs on CPU, 100% free)
    """
```

### Error Handling
- Use try/except blocks for external API calls and file operations
- Catch specific exceptions when possible
- Return user-friendly error messages in Streamlit
```python
try:
    embeddings = get_embeddings()
except Exception as e:
    st.error(f"Embedding failed: {e}")
```
- Handle HTML errors separately (common with API connection issues):
```python
if "<html" in error_msg.lower() or "<!doctype" in error_msg.lower():
    st.error("API Connection Error...")
```

### Streamlit Patterns
- Use `st.session_state` for persistent state across reruns
- Initialize session state at the top of render functions
- Use `st.spinner()` for async operations
- Use streaming responses for LLM output:
```python
for chunk in chain.stream(prompt):
    full_response += chunk
    response_placeholder.write(full_response + "▌")
```

### LangChain Patterns
- Use `ChatPromptTemplate.from_messages()` for prompts
- Chain components with `|` operator
- Use `with_fallbacks()` for resilient LLM chains

### File Handling
- Use `io.BytesIO()` for in-memory PDF handling
- Never save uploaded files to disk (keep in memory)

### Environment Variables
- Load with `load_dotenv()` at module level
- Use `os.getenv()` with defaults
- Never commit `.env` files

## API Endpoints

The FastAPI server exposes these endpoints for programmatic usage:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/api/models` | GET | List available LLM models |
| `/api/cover-letter` | POST | Generate cover letter |
| `/api/analyze` | POST | Resume analysis (any action) |
| `/api/chat` | POST | Document Q&A with PDF |

Example:
```bash
curl -X POST http://localhost:8601/api/cover-letter \
  -H "Content-Type: application/json" \
  -d '{"resume_text": "...", "job_description": "..."}'
```

## Testing

- No formal test suite exists currently
- Manual testing via `streamlit run app.py`
- Test with sample PDFs and resumes

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `OPEN_CODE_ZEN_API_KEY` | Zen API key for Claude | Yes |
| `ANTHROPIC_API_KEY` | Anthropic API key (alias) | Yes |
| `GOOGLE_API_KEY` | Gemini API key for embeddings | No (HuggingFace fallback) |
| `HF_TOKEN` | HuggingFace token | No |
| `ANTHROPIC_BASE_URL` | Custom API base URL | No |
| `API_PORT` | FastAPI server port (default: 8601) | No |