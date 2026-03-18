# Career & Doc Copilot 🚀

A dual-purpose AI assistant built with Python, Streamlit, and LangChain.

## 🏗️ Architecture & Tech Stack
- **UI Framework:** Streamlit
- **AI Orchestration:** LangChain
- **Embeddings Model:** Google Gemini API (Free Tier)
- **Generation Model:** Claude 3.5 Sonnet (via Open Code Zen API)
- **Vector Database:** ChromaDB (Local)
- **PDF Parsing:** `pypdf`

## 🤖 The Agents

This application features two distinct AI "Modes" or Agents, accessible via a sidebar toggle.

### Agent 1: DocuChat (RAG Researcher)
**Goal:** Answer user questions strictly based on a large uploaded PDF document (e.g., manuals, textbooks).
**Workflow:**
1. **Ingestion:** User uploads a PDF. The app parses it using `pypdf`, splits it into ~1000-character chunks, converts chunks to vectors using Gemini Embeddings, and stores them in a local ChromaDB instance.
2. **Retrieval:** User asks a question. The app embeds the question, queries ChromaDB for the top 3 most relevant text chunks.
3. **Generation:** The retrieved chunks and the user's question are sent to Claude 3.5 Sonnet with a strict prompt: *"Answer the question using ONLY the provided context."*

### Agent 2: CareerCopilot (Expert Recruiter)
**Goal:** Analyze a user's resume against a specific Job Description and provide actionable feedback or generate a cover letter.
**Workflow:**
1. **Ingestion (ATS Check):** User uploads a Resume PDF. The app extracts text using `pypdf`. If the text is garbled or too short, it warns the user that their formatting is not ATS-friendly.
2. **Context Stuffing:** The entire parsed resume and the user-provided Job Description are stuffed directly into the prompt (No Vector DB needed).
3. **Execution (via Claude 3.5 Sonnet):**
   - **Find Flaws:** Prompts the AI to act as a harsh but constructive technical recruiter, identifying missing keywords or weak bullet points.
   - **Get Recommendations:** Prompts the AI to suggest specific additions or rewrites to align the resume with the JD.
   - **Generate Cover Letter:** Prompts the AI to write a highly tailored, professional cover letter based *only* on the true facts in the resume.

## 📂 Directory Structure
- `/app.py` - Main Streamlit entry point & navigation.
- `/components/doc_chat.py` - UI and logic for Agent 1.
- `/components/resume_analyzer.py` - UI and logic for Agent 2.
- `/utils/pdf_handler.py` - ATS validation and text extraction.
- `/utils/llm_factory.py` - LangChain setup for Gemini and Claude.
- `/utils/prompts.py` - System prompts for the agents.
- `/.env` - Environment variables (API Keys).