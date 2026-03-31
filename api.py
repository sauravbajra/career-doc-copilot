import os
import json
import tempfile
from io import BytesIO

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

load_dotenv()

app = FastAPI(title="Career & Doc Copilot API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from utils.llm_factory import get_llm, get_ollama_models, get_zen_models, ZEN_MODELS
from utils.pdf_handler import extract_text_from_pdf
from utils.prompts import get_resume_analyzer_prompt, get_qa_prompt


class CoverLetterRequest(BaseModel):
    resume_text: str
    job_description: str
    model: str | None = None


class AnalyzeRequest(BaseModel):
    resume_text: str
    job_description: str
    action: str
    model: str | None = None


class ChatRequest(BaseModel):
    question: str
    collection_name: str = "doc_chat"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/models")
def list_models():
    """List all available LLM models."""
    zen_models = get_zen_models()
    try:
        ollama_models = get_ollama_models()
    except Exception:
        ollama_models = []

    return {
        "zen": [{"id": m, "name": ZEN_MODELS.get(m, m)} for m in zen_models],
        "ollama": ollama_models,
    }


@app.post("/api/cover-letter")
def generate_cover_letter(request: CoverLetterRequest):
    """Generate a cover letter based on resume and job description."""
    try:
        llm = get_llm(provider="zen", model_name=request.model)
        prompt = get_resume_analyzer_prompt("Generate Cover Letter")
        chain = prompt | llm

        response = chain.invoke(
            {
                "job_description": request.job_description,
                "resume_text": request.resume_text,
            }
        )

        return {"cover_letter": response.content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analyze")
def analyze_resume(request: AnalyzeRequest):
    """Analyze resume and perform action (Find Flaws, Get Recommendations, etc.)."""
    valid_actions = [
        "Find Flaws",
        "Get Recommendations",
        "Generate Cover Letter",
        "Tailor Resume",
        "Screening Call Prep",
        "Technical Assessment Prep",
        "Technical Interview Prep",
        "Behavioral Interview Prep",
    ]

    if request.action not in valid_actions:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid action. Must be one of: {valid_actions}",
        )

    try:
        llm = get_llm(provider="zen", model_name=request.model)
        prompt = get_resume_analyzer_prompt(request.action)
        chain = prompt | llm

        response = chain.invoke(
            {
                "job_description": request.job_description,
                "resume_text": request.resume_text,
            }
        )

        return {"result": response.content, "action": request.action}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat")
async def chat_with_document(
    question: str = Form(...),
    file: UploadFile = File(...),
):
    """Chat with a PDF document."""
    try:
        file_bytes = await file.read()
        text = extract_text_from_pdf(file_bytes)

        if not text.strip():
            raise HTTPException(
                status_code=400,
                detail="Could not extract text from PDF",
            )

        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000, chunk_overlap=150
        )
        docs = [
            Document(page_content=chunk) for chunk in text_splitter.split_text(text)
        ]

        from utils.llm_factory import get_embeddings

        embeddings = get_embeddings()

        collection_name = f"api_{file.filename}"
        vector_store = Chroma.from_documents(
            documents=docs,
            embedding=embeddings,
            collection_name=collection_name,
        )

        retriever = vector_store.as_retriever(search_kwargs={"k": 3})
        llm = get_llm(provider="zen", model_name=None)
        qa_prompt = get_qa_prompt()

        def format_docs(docs):
            return "\n\n".join(doc.page_content for doc in docs)

        rag_chain = (
            {
                "context": retriever | format_docs,
                "question": RunnablePassthrough(),
            }
            | qa_prompt
            | llm
            | StrOutputParser()
        )

        response = rag_chain.invoke(question)

        vector_store.delete_collection()

        return {"answer": response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("API_PORT", 8601))
    uvicorn.run(app, host="0.0.0.0", port=port)
