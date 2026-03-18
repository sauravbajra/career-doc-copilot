import streamlit as st
import tempfile
import os
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from utils.pdf_handler import extract_text_from_pdf
from utils.llm_factory import get_embeddings, get_llm
from utils.prompts import get_qa_prompt
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser


def init_doc_chat_session():
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "vector_store" not in st.session_state:
        st.session_state.vector_store = None
    if "processed_doc" not in st.session_state:
        st.session_state.processed_doc = None


def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)


def render_doc_chat():
    st.header("📚 DocuChat: Chat with your PDF")
    st.markdown(
        "Upload a large document (textbook, manual, report) and ask questions about it."
    )
    init_doc_chat_session()

    # 1. Sidebar for Document Upload
    with st.sidebar:
        st.subheader("1. Ingestion")
        uploaded_file = st.file_uploader(
            "Upload a Document (PDF)", type=["pdf"], key="doc_uploader"
        )

        # Only process if a new file is uploaded
        if uploaded_file and uploaded_file.name != st.session_state.processed_doc:
            if st.button("Process Document", type="primary"):
                with st.spinner("Extracting and Chunking text..."):
                    # Extract text
                    file_bytes = uploaded_file.read()
                    text = extract_text_from_pdf(file_bytes)

                    if not text.strip():
                        st.error(
                            "Could not extract text from this PDF. It might be an image."
                        )
                        return

                    # Split into chunks
                    text_splitter = RecursiveCharacterTextSplitter(
                        chunk_size=1000, chunk_overlap=150
                    )
                    docs = [
                        Document(page_content=chunk)
                        for chunk in text_splitter.split_text(text)
                    ]

                    st.info(
                        f"Created {len(docs)} chunks. Generating embeddings (this may take a moment)..."
                    )

                    try:
                        # Create Vector Store
                        embeddings = get_embeddings()
                        vector_store = Chroma.from_documents(
                            documents=docs,
                            embedding=embeddings,
                            collection_name="doc_chat",
                        )
                        st.session_state.vector_store = vector_store
                        st.session_state.processed_doc = uploaded_file.name
                        # Clear old messages
                        st.session_state.messages = []
                        st.success("✅ Document embedded and ready to chat!")
                    except Exception as e:
                        st.error(f"Embedding failed: {e}")

        if st.session_state.processed_doc:
            st.success(f"Currently active: **{st.session_state.processed_doc}**")
            if st.button("Clear Memory & Upload New"):
                st.session_state.vector_store = None
                st.session_state.processed_doc = None
                st.session_state.messages = []
                st.rerun()

    # 2. Chat Interface
    if st.session_state.vector_store is None:
        st.info(
            "👈 Please upload and process a document in the sidebar to begin chatting."
        )
        return

    st.divider()

    # Display chat history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            # Use write() instead of markdown() to avoid LaTeX parsing
            st.write(message["content"])

    # User input
    if prompt := st.chat_input("Ask a question about your document..."):
        # Add user message to history
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Retrieve & Generate
        with st.chat_message("assistant"):
            try:
                retriever = st.session_state.vector_store.as_retriever(
                    search_kwargs={"k": 3}
                )
                llm = get_llm(
                    provider=st.session_state.llm_provider,
                    model_name=st.session_state.llm_model,
                )
                qa_prompt = get_qa_prompt()

                # Setup RAG chain
                rag_chain = (
                    {
                        "context": retriever | format_docs,
                        "question": RunnablePassthrough(),
                    }
                    | qa_prompt
                    | llm
                    | StrOutputParser()
                )

                response_placeholder = st.empty()
                full_response = ""

                with st.spinner("Searching document & Thinking..."):
                    # Execute chain and stream response
                    for chunk in rag_chain.stream(prompt):
                        full_response += chunk
                        response_placeholder.write(full_response + "▌")

                # Final display without LaTeX parsing
                response_placeholder.write(full_response)

                # Add assistant message to history
                st.session_state.messages.append(
                    {"role": "assistant", "content": full_response}
                )
            except Exception as e:
                error_msg = str(e)
                # If the error looks like HTML, don't try to render it as markdown
                if "<html" in error_msg.lower() or "<!doctype" in error_msg.lower():
                    st.error(
                        "API Connection Error: Received an HTML error page instead of a valid JSON response. Please check your API Base URL."
                    )
                    with st.expander("Show raw HTML error"):
                        st.code(error_msg, language="html")
                else:
                    st.error(f"Error during generation:\n\n{error_msg}")
