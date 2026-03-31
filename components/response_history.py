import streamlit as st
from utils.storage import get_responses, delete_response, get_distinct_actions


def render_response_history():
    st.header("📋 Review Past Responses")
    st.markdown("Browse and review your previous AI-generated responses.")

    # Filter by action type
    actions = ["All"] + get_distinct_actions()
    if not actions or actions == ["All"]:
        st.info(
            "No responses saved yet. Generate some responses in CareerCopilot first!"
        )
        return

    selected_action = st.selectbox("Filter by action:", actions, key="history_filter")

    # Load responses
    responses = get_responses(action=selected_action)

    if not responses:
        st.info("No responses found for this filter.")
        return

    st.markdown(f"**{len(responses)} response(s) found**")
    st.divider()

    # Display each response
    for resp in responses:
        resp_id = resp["id"]
        action = resp["action"]
        timestamp = resp["created_at"]
        filename = resp["resume_filename"] or "N/A"
        llm_provider = resp.get("llm_provider") or ""
        llm_model = resp.get("llm_model") or ""

        model_display = (
            f"{llm_provider}:{llm_model}" if llm_provider and llm_model else "N/A"
        )

        # Truncate timestamp for display
        display_time = timestamp[:16] if timestamp else "Unknown"

        with st.expander(
            f"📅 {display_time}  |  {action}  |  📄 {filename}  |  🤖 {model_display}"
        ):
            # Job description
            st.subheader("Job Description")
            jd = resp["job_description"] or "N/A"
            st.text_area(
                "Job Description",
                value=jd,
                height=100,
                disabled=True,
                key=f"jd_{resp_id}",
                label_visibility="hidden",
            )

            # AI Response
            st.subheader("AI Response")
            st.write(resp["response_text"])

            # Download as text file
            st.download_button(
                label="📥 Download as TXT",
                data=resp["response_text"],
                file_name=f"{action.lower().replace(' ', '_')}_{resp_id}.txt",
                mime="text/plain",
                key=f"download_{resp_id}",
            )

            # Delete button
            if st.button("🗑️ Delete", key=f"delete_{resp_id}", type="secondary"):
                delete_response(resp_id)
                st.rerun()
