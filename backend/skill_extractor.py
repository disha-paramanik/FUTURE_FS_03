"""
skill_extractor.py
-------------------
Loads a configurable skill dictionary (data/skills.json) and extracts
skill mentions from raw text (resume or job description) using
case-insensitive, word-boundary-aware matching.

This is a rule-based NLP technique (lexicon/dictionary matching), which
is combined with the statistical TF-IDF similarity in nlp_processor.py
to produce a more explainable overall score than either technique alone.
"""

import json
import os
import re

_SKILLS_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "skills.json"
)


def load_skill_dictionary():
    """
    Loads the skill dictionary from data/skills.json and flattens it
    into a single sorted list of unique skill names.
    """
    with open(_SKILLS_FILE, "r", encoding="utf-8") as f:
        categories = json.load(f)

    all_skills = []
    for skill_list in categories.values():
        all_skills.extend(skill_list)

    # Deduplicate while preserving longest-first order (helps multi-word
    # skills like "Machine Learning" match before a shorter partial skill).
    unique_skills = sorted(set(all_skills), key=len, reverse=True)
    return unique_skills


# Loaded once at import time; data/skills.json can be edited without
# touching code to extend the recognized skill set.
SKILL_LIST = load_skill_dictionary()

# Pre-compile regex patterns for each skill (word-boundary, case-insensitive).
# Special characters in skill names (C++, C#, Node.js) are escaped safely.
_SKILL_PATTERNS = [
    (skill, re.compile(r"(?<![A-Za-z0-9])" + re.escape(skill) + r"(?![A-Za-z0-9])", re.IGNORECASE))
    for skill in SKILL_LIST
]


def extract_skills(text):
    """
    Extracts all recognized skills mentioned in the given text.

    Args:
        text (str): raw resume or job description text.

    Returns:
        list[str]: sorted list of unique matched skills (original casing
                    from the skill dictionary, not the source text).
    """
    if not text:
        return []

    found = set()
    for skill, pattern in _SKILL_PATTERNS:
        if pattern.search(text):
            found.add(skill)

    return sorted(found)


def compare_skills(resume_skills, jd_skills):
    """
    Compares resume skills against job-description-required skills.

    Returns:
        dict with:
            matched_skills (list)
            missing_skills (list)
            skill_match_percentage (float, 0-100)
    """
    resume_set = set(resume_skills)
    jd_set = set(jd_skills)

    if not jd_set:
        return {
            "matched_skills": sorted(resume_set),
            "missing_skills": [],
            "skill_match_percentage": 0.0,
        }

    matched = sorted(resume_set & jd_set)
    missing = sorted(jd_set - resume_set)
    percentage = round((len(matched) / len(jd_set)) * 100, 2)

    return {
        "matched_skills": matched,
        "missing_skills": missing,
        "skill_match_percentage": percentage,
    }
