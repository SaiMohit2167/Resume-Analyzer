"""
analyzer/resume_extractor.py
Extracts personal information from raw resume text using regex patterns.
Extracts: name, email, phone, GitHub URL, LinkedIn URL.
"""
import re


# ─── Email ────────────────────────────────────────────────────────────────────

def extract_email(text):
    """Return the first valid email address found in the text."""
    pattern = r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"
    match = re.search(pattern, text)
    return match.group() if match else ""


# ─── Phone ────────────────────────────────────────────────────────────────────

def extract_phone(text):
    """
    Return the first phone number found.
    Handles formats: +91-9876543210, (123) 456-7890, 9876543210, etc.
    """
    patterns = [
        r"\+?\d[\d\s\-().]{8,17}\d",   # international with separators
        r"\b\d{10}\b",                  # plain 10-digit
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            candidate = match.group().strip()
            # Filter out obvious non-phones (all same digit, CGPA-like values)
            digits = re.sub(r"\D", "", candidate)
            if len(digits) >= 7:
                return candidate
    return ""


# ─── Name ─────────────────────────────────────────────────────────────────────

# Common section headers to skip when detecting the name
_SKIP_WORDS = {
    "resume", "curriculum", "vitae", "cv", "profile", "objective",
    "summary", "education", "experience", "skills", "projects",
    "contact", "email", "phone", "address", "references", "linkedin",
    "github", "certifications", "languages", "interests", "awards",
    "publications", "volunteer", "declaration", "declaration:"
}


def extract_name(text):
    """
    Heuristically extract the candidate's name from the first few lines.
    Returns the most likely name or an empty string.
    """
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    for line in lines[:15]:
        # Skip lines that look like section headers or have too many words
        words = line.split()
        if len(words) < 2 or len(words) > 5:
            continue
        # Skip lines containing common non-name tokens
        lower = line.lower()
        if any(skip in lower for skip in _SKIP_WORDS):
            continue
        # Skip lines with special characters that suggest they're not names
        if re.search(r"[@|/\\:;,\d]", line):
            continue
        # Must be mostly alphabetic
        alpha_ratio = sum(c.isalpha() or c.isspace() for c in line) / len(line)
        if alpha_ratio > 0.80:
            return line.title()
    return ""


# ─── GitHub URL ───────────────────────────────────────────────────────────────

def extract_github(text):
    """Return the first GitHub profile URL found."""
    pattern = r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9_\-]+"
    match = re.search(pattern, text, re.IGNORECASE)
    return match.group() if match else ""


# ─── LinkedIn URL ─────────────────────────────────────────────────────────────

def extract_linkedin(text):
    """Return the first LinkedIn profile URL found."""
    pattern = r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_\-]+"
    match = re.search(pattern, text, re.IGNORECASE)
    return match.group() if match else ""


# ─── Certifications ───────────────────────────────────────────────────────────

_CERT_KEYWORDS = [
    "certified", "certification", "certificate", "AWS Certified",
    "Google Certified", "Microsoft Certified", "Oracle Certified",
    "Cisco Certified", "CCNA", "CCNP", "CompTIA", "PMP", "ITIL",
    "Scrum Master", "OSCP", "CEH", "CPA", "CFA",
    "Udemy", "Coursera", "edX", "LinkedIn Learning", "NPTEL",
]


def extract_certifications(text):
    """Extract lines that mention certifications."""
    found = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        lower = stripped.lower()
        if any(kw.lower() in lower for kw in _CERT_KEYWORDS):
            if len(stripped) < 150:
                found.append(stripped)
    # Deduplicate while preserving order
    seen = set()
    unique = []
    for item in found:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique[:10]


# ─── Languages ────────────────────────────────────────────────────────────────

_KNOWN_LANGUAGES = [
    "English", "Hindi", "Tamil", "Telugu", "Kannada", "Malayalam",
    "Marathi", "Bengali", "Gujarati", "Punjabi", "Urdu",
    "French", "German", "Spanish", "Arabic", "Chinese", "Japanese",
    "Korean", "Russian", "Portuguese", "Italian"
]


def extract_languages(text):
    """Detect spoken/written languages mentioned in the resume."""
    found = []
    text_lower = text.lower()
    for lang in _KNOWN_LANGUAGES:
        # Word-boundary match to avoid partial matches
        if re.search(r"\b" + re.escape(lang.lower()) + r"\b", text_lower):
            found.append(lang)
    return found