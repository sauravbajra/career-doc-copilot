import os
import httpx
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_ollama import ChatOllama

load_dotenv()

# Available models via OpenCode Zen
ZEN_MODELS = {
    "claude-sonnet-4-5": "Claude Sonnet 4.5",
    "minimax-m2.5-free": "MiniMax M2.5 Free",
    "minimax-m2.5": "MiniMax M2.5",
    "kimi-k2.5": "Kimi K2.5",
    "mimo-v2-pro-free": "MiMo V2 Pro Free",
    "mimo-v2-omni-free": "MiMo V2 Omni Free",
    "nemotron-3-super-free": "Nemotron 3 Super Free",
}


def get_zen_models() -> list[str]:
    """Returns list of available Zen model IDs."""
    return list(ZEN_MODELS.keys())


def get_ollama_models():
    """Returns list of available Ollama models."""
    try:
        response = httpx.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            data = response.json()
            return [m["name"] for m in data.get("models", [])]
    except Exception:
        pass
    return []


def get_llm(provider="zen", model_name=None):
    """
    Returns a LangChain chat model instance.

    Args:
        provider: "zen" (default) or "ollama"
        model_name: Optional model name (for zen: claude-sonnet-4-5 or minimax-m2.5-free;
                    for ollama: auto-detects if not provided)

    Returns:
        LangChain chat model with fallback chain (for Claude) or single model
    """
    if provider == "ollama":
        # Use Ollama - Local LLM
        available_models = get_ollama_models()

        if not available_models:
            raise ValueError("No Ollama models found. Make sure Ollama is running.")

        # Use provided model or default to first available
        ollama_model = model_name if model_name else available_models[0]

        return ChatOllama(
            model=ollama_model,
            temperature=0.2,
        )

    # Zen provider — get API key and base URL
    zen_api_key = os.getenv("OPEN_CODE_ZEN_API_KEY", "")
    if not zen_api_key:
        zen_api_key = os.getenv("ANTHROPIC_API_KEY", "")

    zen_model = model_name or "claude-sonnet-4-5"

    # Non-Claude models — use OpenAI-compatible chat completions endpoint
    if zen_model != "claude-sonnet-4-5":
        return ChatOpenAI(
            model=zen_model,
            api_key=zen_api_key,
            base_url="https://opencode.ai/zen/v1",
            temperature=0.2,
        )

    # Claude Sonnet 4.5 — uses Anthropic messages endpoint (with fallbacks)
    base_url = os.getenv("ANTHROPIC_BASE_URL") or os.getenv(
        "OPEN_CODE_ZEN_BASE_URL", "https://api.anthropic.com"
    )

    primary_kwargs = {
        "model_name": "claude-sonnet-4-5",
        "anthropic_api_key": zen_api_key,
        "temperature": 0.2,
    }

    if base_url and base_url != "https://api.anthropic.com":
        clean_base_url = base_url
        if clean_base_url.endswith("/v1/messages"):
            clean_base_url = clean_base_url[:-12]
        primary_kwargs["anthropic_api_url"] = clean_base_url

    primary_llm = ChatAnthropic(**primary_kwargs)

    # Fallback 1: Gemini 3.1 Pro via Open Code Zen (using OpenAI format)
    fallback_base_url = os.getenv("OPEN_CODE_ZEN_BASE_URL", "https://opencode.ai/zen")
    if fallback_base_url.endswith("/v1/messages"):
        fallback_base_url = fallback_base_url[:-12]

    gemini_fallback_llm = ChatOpenAI(
        model="gemini-3.1-pro",
        api_key=zen_api_key,
        base_url=f"{fallback_base_url}/v1"
        if not fallback_base_url.endswith("/v1")
        else fallback_base_url,
        temperature=0.2,
    )

    # Fallback 2: Ollama (local) if available
    ollama_fallback_llm = None
    try:
        available_models = get_ollama_models()
        if available_models:
            ollama_fallback_llm = ChatOllama(
                model=available_models[0],
                temperature=0.2,
            )
    except Exception:
        pass

    # Build fallback chain: Claude → Gemini → Ollama
    fallbacks = [gemini_fallback_llm]
    if ollama_fallback_llm:
        fallbacks.append(ollama_fallback_llm)

    return primary_llm.with_fallbacks(fallbacks)


def get_embeddings():
    """
    Returns an embeddings instance with automatic fallback:
    - Primary: Google Gemini embeddings (if GOOGLE_API_KEY is set)
    - Fallback: HuggingFace local embeddings (runs on CPU, 100% free, zero rate limits)
    """
    google_api_key = os.getenv("GOOGLE_API_KEY", "")

    # If Google API key is provided, use Gemini embeddings
    if google_api_key:
        return GoogleGenerativeAIEmbeddings(
            model="gemini-embedding-001",
            google_api_key=google_api_key,
            task_type="retrieval_document",
        )

    # Otherwise, fall back to local HuggingFace embeddings
    # Set HF_TOKEN in environment if you have one (optional, only needed for gated models)
    # The HuggingFace library will automatically pick it up from the environment
    if os.getenv("HF_TOKEN"):
        os.environ["HUGGING_FACE_HUB_TOKEN"] = os.getenv("HF_TOKEN")

    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )
