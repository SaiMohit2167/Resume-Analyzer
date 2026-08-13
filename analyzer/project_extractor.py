"""
analyzer/project_extractor.py
Extracts project entries from resume text.
Returns a list of project description strings.
"""
import re

_PROJECT_HEADERS = [
    "projects", "personal projects", "academic projects",
    "key projects", "notable projects", "project work",
    "project experience",
]

_STOP_HEADERS = [
    "education", "skills", "experience", "certifications",
    "achievements", "awards", "contact", "languages",
    "interests", "objective", "summary", "publications",
    "references", "internship",
]

# Verbs that often start a project description
_PROJECT_VERBS = [
    "developed", "built", "created", "designed", "implemented",
    "deployed", "engineered", "coded", "programmed", "integrated",
    "automated", "optimized", "migrated", "launched", "published",
    "architected", "contributed", "maintained", "led", "managed",
]

# Tech stack indicators inside project lines
_TECH_INDICATORS = [
    "using", "with", "via", "python", "flask", "react", "node",
    "django", "ml", "tensorflow", "pytorch", "sql", "mongodb",
    "html", "css", "javascript", "java", "android", "flutter",
]


def extract_projects(text):
    """
    Extract project entries from resume text.
    Returns a list of project strings.
    """
    lines = [l.strip() for l in text.splitlines()]
    projects = []
    in_section = False
    buffer = []

    for line in lines:
        if not line:
            if buffer:
                entry = " ".join(buffer)
                if entry not in projects and len(entry) > 10:
                    projects.append(entry)
                buffer = []
            continue

        lower = line.lower()

        # Detect project section header
        if any(h in lower for h in _PROJECT_HEADERS) and len(line.split()) < 6:
            in_section = True
            continue

        # Stop at another major section
        if in_section and any(h in lower for h in _STOP_HEADERS) and len(line.split()) < 6:
            in_section = False
            if buffer:
                entry = " ".join(buffer)
                if entry not in projects:
                    projects.append(entry)
                buffer = []
            continue

        # Check for project-like lines outside of detected section
        starts_with_verb = any(lower.startswith(v) for v in _PROJECT_VERBS)
        has_tech = any(t in lower for t in _TECH_INDICATORS)

        if in_section or (starts_with_verb and has_tech):
            if len(line) < 250:
                buffer.append(line)
            elif in_section and len(line) < 100:
                # Likely a project title inside the section
                buffer.append(line)

    if buffer:
        entry = " ".join(buffer)
        if entry not in projects:
            projects.append(entry)

    return projects[:8]  # Cap at 8 project entries