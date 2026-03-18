from langchain_core.prompts import ChatPromptTemplate


def get_resume_analyzer_prompt(action: str):
    """
    Returns the appropriate ChatPromptTemplate based on the user's selected action.
    """
    if action == "Find Flaws":
        sys_msg = (
            "You are a ruthless but constructive Senior Technical Recruiter. "
            "Analyze the provided candidate's resume against the provided job description. "
            "List exactly 3 critical flaws and 3 actionable recommendations to improve their chances of getting an interview. "
            "Focus strictly on content alignment, missing keywords, weak verbs, or irrelevant experience."
        )
    elif action == "Get Recommendations":
        sys_msg = (
            "You are an expert career coach and technical recruiter. "
            "Analyze the provided resume and job description. "
            "Suggest 3-5 specific bullet points or keywords the candidate should add or rewrite to align perfectly with the JD. "
            "Provide the EXACT rewritten bullet points based ONLY on true facts found elsewhere in their resume."
        )
    elif action == "Generate Cover Letter":
        sys_msg = (
            "You are an expert career coach and technical copywriter. "
            "Write a highly tailored, professional cover letter based ONLY on the true facts in the provided resume. "
            "Align the candidate's experience perfectly with the core needs of the job description. "
            "Do NOT make up any experience or metrics. "
            "Keep it concise, engaging, modern, and professional. Output directly into the letter body without preamble."
        )
    else:
        sys_msg = "You are a helpful assistant."

    return ChatPromptTemplate.from_messages(
        [
            ("system", sys_msg),
            (
                "human",
                "Here is the target Job Description:\n<job_description>\n{job_description}\n</job_description>\n\nHere is the parsed ATS-friendly Resume:\n<resume_text>\n{resume_text}\n</resume_text>",
            ),
        ]
    )


def get_qa_prompt():
    """
    Returns the ChatPromptTemplate for answering questions based on the PDF context.
    """
    return ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are an intelligent document assistant. Answer the user's question clearly and concisely using ONLY the provided context. If the context does not contain the answer, say 'I cannot answer this based on the provided document.'",
            ),
            (
                "human",
                "Context:\n<context>\n{context}\n</context>\n\nQuestion: {question}",
            ),
        ]
    )
