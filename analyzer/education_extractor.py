"""
analyzer/education_extractor.py
Extracts education-related lines from resume text.
Returns a list of education entry strings.
"""
import re

# Degree patterns for section detection
_DEGREE_PATTERNS = [
    r"\bB\.?Tech\b", r"\bM\.?Tech\b", r"\bB\.?E\.?\b", r"\bM\.?E\.?\b",
    r"\bB\.?Sc\b", r"\bM\.?Sc\b", r"\bBCA\b", r"\bMCA\b",
    r"\bBachelor\b", r"\bMaster\b", r"\bPh\.?D\b", r"\bDiploma\b",
    r"\bMBA\b", r"\bB\.?Com\b", r"\bM\.?Com\b",
]

# Institution markers
_INSTITUTION_MARKERS = [
    "university", "college", "institute", "school", "academy",
    "iit", "nit", "bits", "vit", "mit", "university of",
]

# ATS keywords that indicate this is an education section heading
_EDUCATION_HEADERS = ["education", "academic", "qualification", "academics"]


def extract_education(text):
    """
    Extract education entries from resume text.
    Returns a list of education strings (degree + institution lines).
    """
    lines = [l.strip() for l in text.splitlines()]
    education_entries = []
    in_education_section = False
    buffer = []

    for i, line in enumerate(lines):
        if not line:
            # Flush buffer on blank line if we captured something
            if buffer:
                entry = " | ".join(buffer)
                if entry not in education_entries:
                    education_entries.append(entry)
                buffer = []
            continue

        lower = line.lower()

        # Detect education section header
        if any(h in lower for h in _EDUCATION_HEADERS):
            in_education_section = True
            continue

        # Stop at other major section headers
        if in_education_section and _is_section_header(lower):
            in_education_section = False
            if buffer:
                entry = " | ".join(buffer)
                if entry not in education_entries:
                    education_entries.append(entry)
                buffer = []
            continue

        # Check for degree patterns directly
        is_degree_line = any(re.search(p, line, re.IGNORECASE) for p in _DEGREE_PATTERNS)
        is_institution_line = any(m in lower for m in _INSTITUTION_MARKERS)

        if is_degree_line or is_institution_line or in_education_section:
            if len(line) < 200:
                buffer.append(line)

    # Flush remaining buffer
    if buffer:
        entry = " | ".join(buffer)
        if entry not in education_entries:
            education_entries.append(entry)

    # Fallback: keyword search if nothing found
    if not education_entries:
        education_entries = _keyword_fallback(text)

    return education_entries[:5]  # Cap at 5 entries


def _is_section_header(lower_line):
    """Detect common resume section headers to stop extraction."""
    headers = [
        "experience", "skills", "projects", "certifications",
        "achievements", "awards", "internship", "contact",
        "languages", "interests", "objective", "summary",
        "publications", "references"
    ]
    return any(h in lower_line for h in headers) and len(lower_line.split()) < 5


def _keyword_fallback(text):
    """Simple keyword fallback when section detection fails."""
    keywords = [
        "Bachelor", "Master", "B.Tech", "M.Tech", "B.E", "M.E",
        "BCA", "MCA", "PhD", "Diploma", "University", "College",
    ]
    found = []
    for line in text.splitlines():
        stripped = line.strip()
        if any(kw.lower() in stripped.lower() for kw in keywords):
            if 5 < len(stripped) < 200:
                found.append(stripped)
    return list(dict.fromkeys(found))[:5]