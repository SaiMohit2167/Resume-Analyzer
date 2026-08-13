"""
analyzer/skill_extractor.py
Extracts technical skills from resume text using word-boundary matching
against the skills.txt dataset to avoid false positives.
"""
import os
import re


def _get_dataset_path(filename):
    """Return the absolute path to a dataset file."""
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "datasets", filename)


def _load_skills(dataset_path=None):
    """Load the master skills list from the dataset file."""
    if dataset_path is None:
        dataset_path = _get_dataset_path("skills.txt")
    try:
        with open(dataset_path, "r", encoding="utf-8") as f:
            return [s.strip() for s in f.read().splitlines() if s.strip()]
    except FileNotFoundError:
        return []


def extract_skills(text):
    """
    Return a sorted, deduplicated list of skills found in the resume text.
    Uses word-boundary regex matching to prevent partial-word false positives.
    """
    skills_list = _load_skills()
    text_lower = text.lower()
    found = []

    for skill in skills_list:
        # Build a case-insensitive word-boundary pattern
        # Escape special regex chars in skill names (e.g. "C++", "C#")
        escaped = re.escape(skill)
        pattern = r"(?<![A-Za-z0-9])" + escaped + r"(?![A-Za-z0-9])"
        if re.search(pattern, text_lower, re.IGNORECASE):
            found.append(skill)

    return sorted(list(set(found)))