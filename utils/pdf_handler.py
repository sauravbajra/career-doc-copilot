import io
import re
from pypdf import PdfReader


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extracts text from a PDF file byte stream."""
    reader = PdfReader(io.BytesIO(file_bytes))
    text = ""
    for page in reader.pages:
        extracted = page.extract_text()
        if extracted:
            text += extracted + "\n"
    return text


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
