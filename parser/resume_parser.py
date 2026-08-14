"""
parser/resume_parser.py
Handles text extraction from PDF and DOCX resume files.
"""
import os


def extract_text(filepath):
    """
    Detect file type from extension and extract plain text.
    Returns an empty string on unsupported formats or errors.
    """
    ext = os.path.splitext(filepath)[1].lower()

    if ext == ".pdf":
        return _extract_pdf(filepath)
    elif ext == ".docx":
        return _extract_docx(filepath)
    else:
        return ""


def _extract_pdf(filepath):
    """Extract text from a PDF file using pypdf."""
    try:
        from pypdf import PdfReader
        text = ""
        reader = PdfReader(filepath)
        for page in reader.pages:
            text += page.extract_text() or ""
        return text
    except Exception as e:
        print(f"[PDF Parser Error] {e}")
        return ""


def _extract_docx(filepath):
    """Extract text from a DOCX file using docx2txt."""
    try:
        import docx2txt
        text = docx2txt.process(filepath)
        return text if text else ""
    except Exception as e:
        print(f"[DOCX Parser Error] {e}")
        return ""
