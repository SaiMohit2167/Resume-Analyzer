"""
analyzer/ats_engine.py
Multi-factor ATS (Applicant Tracking System) scoring engine.

Score breakdown:
  - Skill Match        : 50 pts  (how many required skills the resume has)
  - Keyword Density    : 20 pts  (relevant keyword richness vs noise)
  - Resume Completeness: 20 pts  (presence of key resume sections)
  - Formatting Signals : 10 pts  (structural quality indicators)

Total: 100 pts
"""
import json
import re
import os

# ─── Helpers ──────────────────────────────────────────────────────────────────

def _get_dataset_path(filename):
    """Return the absolute path to a dataset file."""
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "datasets", filename)


def _load_job_roles(path=None):
    """Load the job roles dataset."""
    if path is None:
        path = _get_dataset_path("job_roles.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _skill_match_score(user_skills, required_skills):
    """
    Return (matched, missing, score_out_of_50).
    Score is proportional to how many required skills are present.
    """
    if not required_skills:
        return [], [], 0

    user_lower = {s.lower() for s in user_skills}
    matched = [s for s in required_skills if s.lower() in user_lower]
    missing = [s for s in required_skills if s.lower() not in user_lower]

    ratio = len(matched) / len(required_skills)
    score = round(ratio * 50)
    return matched, missing, score


def _keyword_density_score(resume_text, required_skills, job_role):
    """
    Award up to 20 pts based on keyword richness in the resume text.
    Checks how many required keywords appear in the raw text (not just skill list).
    Also rewards generic professional keywords.
    """
    professional_keywords = [
        "developed", "implemented", "designed", "built", "deployed",
        "managed", "led", "collaborated", "optimized", "analyzed",
        "created", "maintained", "automated", "integrated", "tested",
        "researched", "contributed", "achieved", "improved", "delivered",
    ]
    text_lower = resume_text.lower()

    # Count required skills appearing in raw text
    skill_hits = sum(
        1 for s in required_skills
        if re.search(r"(?<![a-z])" + re.escape(s.lower()) + r"(?![a-z])", text_lower)
    )
    skill_kw_score = min(10, round((skill_hits / max(len(required_skills), 1)) * 10))

    # Count professional action verbs
    verb_hits = sum(1 for v in professional_keywords if v in text_lower)
    verb_score = min(10, round((verb_hits / len(professional_keywords)) * 10))

    return skill_kw_score + verb_score


def _completeness_score(resume_text, name, email, phone, skills,
                        education, experience, projects, certifications):
    """
    Award up to 20 pts for resume completeness across key sections.
    """
    score = 0
    checks = {
        "Name":           (bool(name), 3),
        "Email":          (bool(email), 3),
        "Phone":          (bool(phone), 2),
        "Skills":         (len(skills) >= 5, 4),
        "Education":      (len(education) >= 1, 3),
        "Experience":     (len(experience) >= 1, 2),
        "Projects":       (len(projects) >= 1, 2),
        "Certifications": (len(certifications) >= 1, 1),
    }
    breakdown = {}
    for section, (present, pts) in checks.items():
        if present:
            score += pts
        breakdown[section] = present
    return score, breakdown


def _formatting_score(resume_text):
    """
    Award up to 10 pts for good formatting signals.
    """
    score = 0
    text_lower = resume_text.lower()

    # Has email link
    if re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", resume_text):
        score += 2
    # Has phone
    if re.search(r"\b\d{10}\b|\+\d{10,}", resume_text):
        score += 2
    # Has GitHub or LinkedIn
    if "github" in text_lower or "linkedin" in text_lower:
        score += 2
    # Resume length is reasonable (200–2000 words)
    word_count = len(resume_text.split())
    if 200 <= word_count <= 2000:
        score += 2
    elif word_count > 50:
        score += 1
    # Has dates (suggests structured experience/education)
    if re.search(r"\b(19|20)\d{2}\b", resume_text):
        score += 2

    return min(score, 10)


# ─── Main ATS Function ────────────────────────────────────────────────────────

def calculate_ats_score(
    resume_text, user_skills, job_role,
    name="", email="", phone="",
    education=None, experience=None,
    projects=None, certifications=None,
):
    """
    Calculate a multi-factor ATS score.

    Returns:
        dict with keys:
          score           – overall ATS score (0–100)
          matched_skills  – list of matched skills
          missing_skills  – list of missing skills
          breakdown       – per-component score dict
          completeness    – section presence dict
    """
    education = education or []
    experience = experience or []
    projects = projects or []
    certifications = certifications or []

    job_roles = _load_job_roles()
    required_skills = job_roles.get(job_role, [])

    # Component scores
    matched, missing, skill_score = _skill_match_score(user_skills, required_skills)
    kw_score = _keyword_density_score(resume_text, required_skills, job_role)
    comp_score, comp_breakdown = _completeness_score(
        resume_text, name, email, phone,
        user_skills, education, experience, projects, certifications
    )
    fmt_score = _formatting_score(resume_text)

    total = skill_score + kw_score + comp_score + fmt_score
    total = max(0, min(100, total))

    return {
        "score": total,
        "matched_skills": matched,
        "missing_skills": missing,
        "breakdown": {
            "skill_match": skill_score,
            "keyword_density": kw_score,
            "completeness": comp_score,
            "formatting": fmt_score,
        },
        "completeness": comp_breakdown,
    }