"""
resume_parser.py
-----------------
Handles reading PDF resumes and extracting raw text from them.

Two extraction backends are supported for robustness:
1. pdfplumber (preferred - better layout / table handling)
2. PyPDF2 (fallback)

If both fail (e.g. a scanned/image-only PDF with no embedded text layer),
a clear, user-friendly error is raised instead of crashing the app.
"""

import os
import pdfplumber
from PyPDF2 import PdfReader


class ResumeParsingError(Exception):
    """Raised when a resume PDF cannot be read or contains no extractable text."""
    pass


def _extract_with_pdfplumber(file_path):
    text_chunks = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_chunks.append(page_text)
    return "\n".join(text_chunks).strip()


def _extract_with_pypdf2(file_path):
    text_chunks = []
    reader = PdfReader(file_path)
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text_chunks.append(page_text)
    return "\n".join(text_chunks).strip()


def extract_text_from_pdf(file_path):
    """
    Extract raw text from a PDF resume.

    Args:
        file_path (str): path to the uploaded PDF file.

    Returns:
        str: extracted raw text.

    Raises:
        ResumeParsingError: if the file cannot be parsed or has no text.
    """
    if not os.path.exists(file_path):
        raise ResumeParsingError("Uploaded file could not be found on the server.")

    if not file_path.lower().endswith(".pdf"):
        raise ResumeParsingError("Unsupported file type. Please upload a PDF resume.")

    text = ""

    # Attempt 1: pdfplumber
    try:
        text = _extract_with_pdfplumber(file_path)
    except Exception:
        text = ""

    # Attempt 2: PyPDF2 fallback if pdfplumber returned nothing
    if not text:
        try:
            text = _extract_with_pypdf2(file_path)
        except Exception:
            text = ""

    if not text or len(text.strip()) < 20:
        raise ResumeParsingError(
            "Could not extract readable text from this PDF. "
            "It may be a scanned/image-only document with no selectable text."
        )

    return text


def get_candidate_name(text, fallback_filename):
    """
    Best-effort guess of candidate name from resume text.
    Falls back to the filename (without extension) if no confident guess exists.

    Heuristic: the first non-empty line that looks like a name
    (2-4 words, mostly alphabetic, no digits, not an email/phone/section header).
    """
    section_headers = {
        "resume", "curriculum vitae", "cv", "objective", "summary",
        "education", "experience", "skills", "projects", "contact",
        "profile", "about me", "personal details"
    }

    lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
    for line in lines[:10]:
        lower = line.lower()
        if lower in section_headers:
            continue
        if "@" in line or any(ch.isdigit() for ch in line):
            continue
        words = line.split()
        if 1 <= len(words) <= 4 and all(w.replace(".", "").isalpha() for w in words):
            return line.title()

    # Fallback to filename
    name = os.path.splitext(os.path.basename(fallback_filename))[0]
    name = name.replace("_", " ").replace("-", " ").strip()
    return name.title() if name else "Unknown Candidate"
