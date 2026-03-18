import streamlit as st
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from components.resume_analyzer import render_resume_analyzer
from components.doc_chat import render_doc_chat
from utils.llm_factory import get_llm, get_ollama_models

# Set page config
st.set_page_config(
    page_title="Career & Doc Copilot",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown(
    """
<style>
    .stApp {
        max-width: 1200px;
        margin: 0 auto;
    }
</style>
""",
    unsafe_allow_html=True,
)


def check_env_vars():
    """Verify that the required API keys are set (only needed for Zen provider)."""
    # Only check for Zen API key if using Zen provider
    if st.session_state.get("llm_provider", "zen") == "zen":
        if not os.getenv("ANTHROPIC_API_KEY") and not os.getenv(
            "OPEN_CODE_ZEN_API_KEY"
        ):
            st.error("⚠️ Missing ANTHROPIC_API_KEY or OPEN_CODE_ZEN_API_KEY")
            st.info("Please add your Open Code Zen API key to the .env file.")
            st.stop()


def main():
    # Initialize session state for LLM provider and model
    if "llm_provider" not in st.session_state:
        st.session_state.llm_provider = "zen"
    if "llm_model" not in st.session_state:
        st.session_state.llm_model = None
    if "llm_instance" not in st.session_state:
        st.session_state.llm_instance = None

    st.sidebar.title("🚀 Copilot Tools")
    st.sidebar.markdown("Select an agent below:")

    # Tool Selection
    tool = st.sidebar.radio(
        "Navigation",
        ("📄 CareerCopilot (Resume)", "📚 DocuChat (RAG)"),
        label_visibility="hidden",
    )

    st.sidebar.divider()

    # LLM Provider Selection
    st.sidebar.subheader("⚙️ LLM Settings")

    llm_provider = st.sidebar.selectbox(
        "Select LLM Provider:",
        ["zen", "ollama"],
        format_func=lambda x: "🔮 Open Code Zen API (Claude)"
        if x == "zen"
        else "💻 Ollama (Local)",
        index=0 if st.session_state.llm_provider == "zen" else 1,
        key="llm_provider_select",
    )

    # Check if provider changed
    previous_provider = st.session_state.get("llm_provider", "zen")
    st.session_state.llm_provider = llm_provider

    provider_changed = previous_provider != llm_provider

    # If Ollama selected, show model dropdown
    selected_model = None
    if llm_provider == "ollama":
        available_models = get_ollama_models()
        if not available_models:
            st.sidebar.error("⚠️ No Ollama models found. Make sure Ollama is running.")
            st.sidebar.code("ollama serve", language="bash")
        else:
            selected_model = st.sidebar.selectbox(
                "Select Ollama Model:",
                available_models,
                index=0,
                key="ollama_model_select",
            )
            st.session_state.llm_model = selected_model
            # Check if model changed too
            if st.session_state.get("llm_model") != selected_model:
                provider_changed = True
            st.session_state.llm_model = selected_model

    # Show current LLM status
    if st.session_state.llm_instance:
        if llm_provider == "ollama":
            st.sidebar.caption(
                f"💻 Using: Ollama ({st.session_state.get('llm_model', 'unknown')})"
            )
        else:
            st.sidebar.caption("🔮 Using: Open Code Zen (Claude Sonnet 4.5)")

    # Store the LLM in session state (recreate if provider/model changed)
    if "llm_instance" not in st.session_state or provider_changed:
        try:
            st.sidebar.info(f"Loading {llm_provider} model...")
            st.session_state.llm_instance = get_llm(
                provider=llm_provider, model_name=selected_model
            )
            st.sidebar.success(f"✅ Loaded: {llm_provider}")
        except Exception as e:
            st.sidebar.error(f"Error loading LLM: {e}")
            st.session_state.llm_instance = None

    st.sidebar.divider()
    st.sidebar.markdown(
        """
        **About**
        
        This dual-purpose AI assistant uses:
        - **Zen API:** Claude Sonnet 4.5 → Gemini fallback
        - **Ollama:** Local models (llama3.2, deepseek-r1, etc.)
        - **Embeddings:** Gemini or HuggingFace (local)
        - **Vector Store:** ChromaDB (local)
        """
    )

    check_env_vars()

    # Render the selected tool
    if tool == "📄 CareerCopilot (Resume)":
        render_resume_analyzer()
    else:
        render_doc_chat()


if __name__ == "__main__":
    main()
