import streamlit as st
from utils.pdf_handler import (
    extract_text,
    extract_docx_paragraphs,
    apply_tailored_paragraphs,
    validate_ats_friendly,
)
from utils.prompts import get_resume_analyzer_prompt
from utils.storage import save_response


def render_resume_analyzer():
    st.header("📄 CareerCopilot: Resume Analyzer")
    st.markdown(
        "Upload your resume and a target job description to get tailored advice or generate a perfectly aligned cover letter."
    )

    # Initialize session state for response persistence
    if "resume_response" not in st.session_state:
        st.session_state.resume_response = None

    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("1. Your Resume")
        uploaded_file = st.file_uploader(
            "Upload Resume (DOCX or PDF)", type=["docx", "pdf"], key="resume_uploader"
        )

    with col2:
        st.subheader("2. Target Role")
        job_description = st.text_area(
            "Paste the Job Description Here", height=150, key="jd_area"
        )
        if job_description:
            st.caption("✅ Job description ready")

    # Clear stored response when inputs change
    current_inputs = (uploaded_file.name if uploaded_file else None, job_description)
    if st.session_state.get("_last_inputs") != current_inputs:
        st.session_state.resume_response = None
        st.session_state._last_inputs = current_inputs

    if uploaded_file and job_description:
        # 1. Parse and Validate
        with st.spinner("Extracting text and checking ATS-friendliness..."):
            file_bytes = uploaded_file.read()
            is_docx = uploaded_file.name.lower().endswith(".docx")
            resume_text = extract_text(file_bytes, uploaded_file.name)

            is_friendly, msg = validate_ats_friendly(resume_text)
            if not is_friendly:
                st.warning(msg)
            else:
                st.success(msg)

        # 2. Action Selection
        st.divider()
        st.subheader("3. Select Action")
        action = st.selectbox(
            "What would you like the AI to do?",
            (
                "Find Flaws",
                "Get Recommendations",
                "Generate Cover Letter",
                "Tailor Resume",
                "Screening Call Prep",
                "Technical Assessment Prep",
                "Technical Interview Prep",
                "Behavioral Interview Prep",
            ),
        )

        # Warn if Tailor Resume with PDF
        if action == "Tailor Resume" and not is_docx:
            st.warning(
                "⚠️ Tailor Resume requires a DOCX upload to preserve your document's formatting. "
                "PDF uploads will only produce plain text output."
            )

        if st.button(f"Run '{action}'", type="primary"):
            if not resume_text.strip():
                st.error(
                    "No text could be extracted from your resume. Please ensure it is a valid DOCX or PDF."
                )
                return

            with st.spinner(f"Analyzing... (Generating {action})"):
                try:
                    llm = st.session_state.llm_instance
                    if not llm:
                        st.error("LLM not initialized. Please check your settings.")
                        return

                    # For Tailor Resume with DOCX, use numbered paragraphs
                    if action == "Tailor Resume" and is_docx:
                        paragraphs = extract_docx_paragraphs(file_bytes)
                        numbered_text = "\n".join(
                            f"[{i}] {text}" for i, text in enumerate(paragraphs)
                        )
                    else:
                        numbered_text = resume_text

                    prompt = get_resume_analyzer_prompt(action)
                    chain = prompt | llm

                    st.markdown("---")
                    st.subheader("Results")
                    response_placeholder = st.empty()

                    # Streaming response
                    full_response = ""
                    for chunk in chain.stream(
                        {
                            "job_description": job_description,
                            "resume_text": numbered_text,
                        }
                    ):
                        full_response += chunk.content
                        response_placeholder.write(full_response + "▌")

                    # Final display without LaTeX parsing
                    response_placeholder.write(full_response)

                    # Store response in session state
                    st.session_state.resume_response = {
                        "action": action,
                        "is_docx": is_docx,
                        "file_bytes": file_bytes,
                        "response": full_response,
                    }

                    # Save response to database
                    save_response(
                        action=action,
                        resume_filename=uploaded_file.name,
                        job_description=job_description,
                        response_text=full_response,
                        llm_provider=st.session_state.get("llm_provider", ""),
                        llm_model=st.session_state.get("llm_model", ""),
                    )

                    # Download buttons based on action
                    if action == "Generate Cover Letter":
                        col_dl, col_cp = st.columns([1, 1])
                        with col_dl:
                            st.download_button(
                                label="📥 Download Cover Letter",
                                data=full_response,
                                file_name="cover_letter.txt",
                                mime="text/plain",
                            )
                        with col_cp:
                            if st.button("📋 Copy to Clipboard", key="copy_clipboard"):
                                import json

                                escaped_text = json.dumps(full_response)
                                st.markdown(
                                    f"""
                                    <script>
                                    navigator.clipboard.writeText({escaped_text});
                                    </script>
                                    """,
                                    unsafe_allow_html=True,
                                )
                                st.toast("Copied to clipboard!", icon="✓")
                    elif action == "Tailor Resume" and is_docx:
                        new_paragraphs = _parse_numbered_output(
                            full_response, len(paragraphs)
                        )
                        if new_paragraphs:
                            docx_bytes = apply_tailored_paragraphs(
                                file_bytes, new_paragraphs
                            )
                            st.download_button(
                                label="📥 Download Tailored Resume",
                                data=docx_bytes,
                                file_name="tailored_resume.docx",
                                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                            )
                        else:
                            st.warning(
                                "Could not parse the AI output. You can copy the text above manually."
                            )

                except Exception as e:
                    error_msg = str(e)
                    if "<html" in error_msg.lower() or "<!doctype" in error_msg.lower():
                        st.error(
                            "API Connection Error: Received an HTML error page instead of a valid JSON response. Please check your API Base URL."
                        )
                        with st.expander("Show raw HTML error"):
                            st.code(error_msg, language="html")
                    else:
                        st.error(
                            f"An error occurred while connecting to the AI:\n\n{error_msg}"
                        )
        else:
            # Restore from session state if available
            stored = st.session_state.get("resume_response")
            if stored and stored.get("action") == action:
                st.markdown("---")
                st.subheader("Results")
                full_response = stored["response"]
                st.write(full_response)

                if action == "Generate Cover Letter":
                    col_dl, col_cp = st.columns([1, 1])
                    with col_dl:
                        st.download_button(
                            label="📥 Download Cover Letter",
                            data=full_response,
                            file_name="cover_letter.txt",
                            mime="text/plain",
                        )
                    with col_cp:
                        if st.button("📋 Copy to Clipboard", key="copy_clipboard"):
                            import json

                            escaped_text = json.dumps(full_response)
                            st.markdown(
                                f"""
                                <script>
                                navigator.clipboard.writeText({escaped_text});
                                </script>
                                """,
                                unsafe_allow_html=True,
                            )
                            st.toast("Copied to clipboard!", icon="✓")
                elif action == "Tailor Resume" and stored.get("is_docx"):
                    paragraphs = extract_docx_paragraphs(stored["file_bytes"])
                    new_paragraphs = _parse_numbered_output(
                        full_response, len(paragraphs)
                    )
                    if new_paragraphs:
                        docx_bytes = apply_tailored_paragraphs(
                            stored["file_bytes"], new_paragraphs
                        )
                        st.download_button(
                            label="📥 Download Tailored Resume",
                            data=docx_bytes,
                            file_name="tailored_resume.docx",
                            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        )
                    else:
                        st.warning(
                            "Could not parse the AI output. You can copy the text above manually."
                        )


def _parse_numbered_output(text: str, expected_count: int) -> list[str] | None:
    """
    Parses LLM output that uses [N] tags.
    Returns a list of paragraph texts, or None if parsing fails.
    """
    import re

    result = [""] * expected_count
    pattern = re.compile(r"^\[(\d+)\]\s?(.*)$", re.MULTILINE)

    matches = pattern.findall(text)
    if not matches:
        return None

    for idx_str, content in matches:
        idx = int(idx_str)
        if 0 <= idx < expected_count:
            result[idx] = content

    return result
