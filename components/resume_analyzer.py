import streamlit as st
from utils.pdf_handler import extract_text_from_pdf, validate_ats_friendly
from utils.prompts import get_resume_analyzer_prompt


def render_resume_analyzer():
    st.header("📄 CareerCopilot: Resume Analyzer")
    st.markdown(
        "Upload your resume and a target job description to get tailored advice or generate a perfectly aligned cover letter."
    )

    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("1. Your Resume")
        uploaded_file = st.file_uploader(
            "Upload Resume (PDF)", type=["pdf"], key="resume_uploader"
        )

    with col2:
        st.subheader("2. Target Role")
        job_description = st.text_area(
            "Paste the Job Description Here", height=150, key="jd_area"
        )

    if uploaded_file and job_description:
        # 1. Parse and Validate
        with st.spinner("Extracting text and checking ATS-friendliness..."):
            file_bytes = uploaded_file.read()
            resume_text = extract_text_from_pdf(file_bytes)

            is_friendly, msg = validate_ats_friendly(resume_text)
            if not is_friendly:
                st.warning(msg)
            else:
                st.success(msg)

        # 2. Action Selection
        st.divider()
        st.subheader("3. Select Action")
        action = st.radio(
            "What would you like the AI to do?",
            ("Find Flaws", "Get Recommendations", "Generate Cover Letter"),
            horizontal=True,
        )

        if st.button(f"Run '{action}'", type="primary"):
            if not resume_text.strip():
                st.error(
                    "No text could be extracted from your PDF. Please ensure it is ATS-friendly and not an image."
                )
                return

            with st.spinner(f"Analyzing... (Generating {action})"):
                try:
                    llm = st.session_state.llm_instance
                    if not llm:
                        st.error("LLM not initialized. Please check your settings.")
                        return
                    prompt = get_resume_analyzer_prompt(action)
                    chain = prompt | llm

                    st.markdown("---")
                    st.subheader("Results")
                    response_placeholder = st.empty()

                    # Streaming response
                    full_response = ""
                    for chunk in chain.stream(
                        {"job_description": job_description, "resume_text": resume_text}
                    ):
                        full_response += chunk.content
                        response_placeholder.write(full_response + "▌")

                    # Final display without LaTeX parsing
                    response_placeholder.write(full_response)

                    # Add download button for cover letter
                    if action == "Generate Cover Letter":
                        st.download_button(
                            label="📥 Download Cover Letter",
                            data=full_response,
                            file_name="cover_letter.md",
                            mime="text/markdown",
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
                        st.error(
                            f"An error occurred while connecting to the AI:\n\n{error_msg}"
                        )
