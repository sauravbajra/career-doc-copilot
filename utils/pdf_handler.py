import io
import re
from pypdf import PdfReader
from docx import Document


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extracts text from a PDF file byte stream."""
    reader = PdfReader(io.BytesIO(file_bytes))
    text = ""
    for page in reader.pages:
        extracted = page.extract_text()
        if extracted:
            text += extracted + "\n"
    return text


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extracts text from a DOCX file byte stream."""
    doc = Document(io.BytesIO(file_bytes))
    paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
    return "\n".join(paragraphs)


def extract_text(file_bytes: bytes, filename: str) -> str:
    """Extracts text from a file based on its extension."""
    if filename.lower().endswith(".docx"):
        return extract_text_from_docx(file_bytes)
    return extract_text_from_pdf(file_bytes)


def extract_docx_paragraphs(file_bytes: bytes) -> list[str]:
    """Extracts all paragraphs (including empty) from a DOCX file."""
    doc = Document(io.BytesIO(file_bytes))
    return [para.text for para in doc.paragraphs]


def apply_tailored_paragraphs(
    original_file_bytes: bytes, new_texts: list[str]
) -> bytes:
    """
    Loads the original DOCX and replaces each paragraph's text in-place,
    preserving all formatting (bold, font size, color, spacing, bullets).

    Args:
        original_file_bytes: The original DOCX as bytes.
        new_texts: List of replacement texts, one per paragraph.

    Returns:
        The modified DOCX as bytes.
    """
    doc = Document(io.BytesIO(original_file_bytes))

    for i, para in enumerate(doc.paragraphs):
        if i >= len(new_texts):
            break

        new_text = new_texts[i]

        # Skip empty paragraphs (preserve them as-is)
        if not new_text.strip() and not para.text.strip():
            continue

        if not para.runs:
            # Paragraph has no runs, just set text directly
            para.text = new_text
            continue

        # Keep first run's formatting, clear all runs, write new text
        first_run = para.runs[0]
        for run in para.runs:
            run.text = ""
        first_run.text = new_text

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


def validate_ats_friendly(text: str) -> tuple[bool, str]:
    """
    Evaluates if the extracted text is likely ATS-friendly.
    Returns a tuple of (is_friendly: bool, message: str)
    """
    cleaned_text = text.strip()

    # 1. Check if the text is suspiciously short (could be an image or heavily formatted)
    if len(cleaned_text) < 200:
        return (
            False,
            "⚠️ The extracted text is too short. It might be an image-based PDF or contain complex formatting that an ATS cannot read.",
        )

    # 2. Check for an excessive amount of non-alphanumeric or standard punctuation characters
    # (Sometimes bad encoding or complex fonts parse as garbage characters)
    # Count normal characters (letters, numbers, spaces, basic punctuation)
    normal_chars = len(re.findall(r"[A-Za-z0-9\s\.,;:\!\?\-\(\)\[\]/\|@]", text))
    total_chars = len(text)

    if total_chars > 0 and (normal_chars / total_chars) < 0.85:
        return (
            False,
            "⚠️ Too many unrecognized or garbled characters. Ensure the PDF uses standard fonts and isn't heavily styled (e.g., using icons instead of text).",
        )

    return (
        True,
        "✅ Your resume formatting appears to be ATS-friendly and was parsed successfully.",
    )
