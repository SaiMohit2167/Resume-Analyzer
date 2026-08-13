"""
analyzer/experience_extractor.py
Extracts work experience / internship entries from resume text.
Returns a list of experience strings.
"""
import re

# Job title keywords indicating experience
_JOB_TITLE_KEYWORDS = [
    "engineer", "developer", "analyst", "intern", "internship",
    "software", "data", "manager", "lead", "architect",
    "consultant", "researcher", "scientist", "designer",
    "administrator", "specialist", "coordinator", "associate",
    "trainee", "officer", "executive",
]

# Company/org indicators
_COMPANY_KEYWORDS = [
    "pvt", "ltd", "inc", "llc", "technologies", "solutions",
    "systems", "services", "corporation", "company", "labs",
    "studios", "group", "global", "digital",
]

_EXPERIENCE_HEADERS = [
    "experience", "work experience", "professional experience",
    "employment", "career", "internship", "work history",
    "industry experience",
]

_STOP_HEADERS = [
    "education", "skills", "projects", "certifications",
    "achievements", "awards", "contact", "languages",
    "interests", "objective", "summary", "publications",
    "references", "academic",
]

# Date pattern: "Jan 2023 – Dec 2023", "2021 - Present", etc.
_DATE_PATTERN = re.compile(
    r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|"
    r"January|February|March|April|June|July|August|September|"
    r"October|November|December)?\s*\d{4}\s*[-–—to]+\s*"
    r"(?:\d{4}|Present|Current|Now|Till Date)",
    re.IGNORECASE,
)


def extract_experience(text):
    """
    Extract experience/internship lines from resume text.
    Returns a list of experience entry strings.
    """
    lines = [l.strip() for l in text.splitlines()]
    entries = []
    in_section = False
    buffer = []

    for line in lines:
        if not line:
            if buffer:
                entry = " | ".join(buffer)
                if entry not in entries:
                    entries.append(entry)
                buffer = []
            continue

        lower = line.lower()

        # Detect section header
        if any(h in lower for h in _EXPERIENCE_HEADERS) and len(line.split()) < 6:
            in_section = True
            continue

        # Stop at another section header
        if in_section and any(h in lower for h in _STOP_HEADERS) and len(line.split()) < 6:
            in_section = False
            if buffer:
                entry = " | ".join(buffer)
                if entry not in entries:
                    entries.append(entry)
                buffer = []
            continue

        is_date_line = bool(_DATE_PATTERN.search(line))
        is_job_line = any(kw in lower for kw in _JOB_TITLE_KEYWORDS)
        is_company_line = any(kw in lower for kw in _COMPANY_KEYWORDS)

        if in_section or is_date_line or (is_job_line and is_company_line):
            if len(line) < 200:
                buffer.append(line)

    if buffer:
        entry = " | ".join(buffer)
        if entry not in entries:
            entries.append(entry)

    return entries[:6]  # Cap at 6 entries