"""Skill Gap Analysis Engine (pure business logic).

This module is completely independent of Flask so other team modules
(Learner Profile, Recommendations, Progress Tracking) can import and call
``analyze_skill_gap(learner_skills, target_role)`` directly.

Example usage:
    >>> from modules.skill_gap.analysis import analyze_skill_gap
    >>> result = analyze_skill_gap(["python", "SQL", "Docker"], "Data Analyst")
    >>> result["coverage_percentage"]
    25.0
"""

from .career_data import get_all_careers, get_required_skills, resolve_career_name

# Reasonable maximum length for a single skill label to reject junk input.
MAX_SKILL_LENGTH = 60


def normalize_skill(skill):
    """Convert a skill string to a standard comparison key.

    Trims leading/trailing spaces, collapses extra spaces inside the name,
    and converts all characters to lowercase.

    Example:
        "  Power   BI  " -> "power bi"
    """
    return " ".join(skill.strip().split()).lower()


def is_valid_skill(skill):
    """Check whether a cleaned skill string is valid.

    Rules:
        - Must not be empty.
        - Must be at most ``MAX_SKILL_LENGTH`` characters.
        - Must contain at least one letter (rejects '---', '123', '!@#').
          Skills like 'C++', 'C#', 'HTML5', and 'Node.js' are accepted.
    """
    if not skill or len(skill) > MAX_SKILL_LENGTH:
        return False

    return any(char.isalpha() for char in skill)


def clean_learner_skills(learner_skills):
    """Clean, validate, and deduplicate learner skill inputs.

    Accepts either:
        - A list/tuple/set of skill strings, e.g. ``["Python", "sql", "SQL"]``
        - A comma-separated string, e.g. ``"Python, sql, SQL"``

    Returns a list of ``(normalized_key, display_name)`` tuples preserving
    the order in which each unique skill first appeared.
    """
    if learner_skills is None:
        return []

    # Support comma-separated string input as well as Python collections.
    if isinstance(learner_skills, str):
        raw_items = learner_skills.split(",")
    elif isinstance(learner_skills, (list, tuple, set)):
        raw_items = list(learner_skills)
    else:
        raise TypeError(
            "learner_skills must be a list, tuple, set, or comma-separated string."
        )

    cleaned_skills = []
    seen_keys = set()

    for item in raw_items:
        # Safely skip non-string values (e.g., None or numbers).
        if not isinstance(item, str):
            continue

        # Collapse extra internal spaces while keeping readable casing.
        display_name = " ".join(item.strip().split())
        if not is_valid_skill(display_name):
            continue

        normalized_key = normalize_skill(display_name)
        if normalized_key in seen_keys:
            continue

        seen_keys.add(normalized_key)
        cleaned_skills.append((normalized_key, display_name))

    return cleaned_skills


def analyze_skill_gap(learner_skills, target_role):
    """Compare a learner's skills against the required skills for a career.

    Args:
        learner_skills: A collection of skill strings (list/tuple/set) or a
            comma-separated string.
        target_role: Name of the target career role (case-insensitive).

    Returns:
        A dictionary containing:
            - target_role (str): Canonical career role name.
            - existing_skills (list[str]): Cleaned, unique learner skills.
            - required_skills (list[str]): Skills required for the role.
            - matched_skills (list[str]): Required skills the learner already has.
            - missing_skills (list[str]): Required skills the learner needs to learn.
            - additional_skills (list[str]): Learner skills not required for the role.
            - coverage_percentage (float): (Matched / Total Required) * 100.

    Raises:
        ValueError: If ``target_role`` is missing or not in the career database.
        TypeError: If ``learner_skills`` is not a valid collection or string.
    """
    canonical_role = resolve_career_name(target_role)
    if canonical_role is None:
        available = ", ".join(get_all_careers())
        raise ValueError(
            f"Invalid target career: '{target_role}'. Available careers: {available}."
        )

    required_skills = get_required_skills(canonical_role)
    cleaned_learner = clean_learner_skills(learner_skills)

    # Map normalized required skill names to their official display names.
    required_lookup = {
        normalize_skill(skill): skill for skill in required_skills
    }

    # Collect normalized keys the learner possesses for fast comparison.
    learner_keys = {key for key, _ in cleaned_learner}

    matched_skills = []
    missing_skills = []

    for required_skill in required_skills:
        required_key = normalize_skill(required_skill)
        if required_key in learner_keys:
            matched_skills.append(required_skill)
        else:
            missing_skills.append(required_skill)

    # Build deduplicated existing and additional skill lists.
    # For matched skills, prefer the canonical casing from the career database.
    existing_skills = []
    additional_skills = []

    for key, display_name in cleaned_learner:
        if key in required_lookup:
            existing_skills.append(required_lookup[key])
        else:
            existing_skills.append(display_name)
            additional_skills.append(display_name)

    # Formula: Skill Coverage = (Matched Skills / Total Required Skills) * 100
    total_required = len(required_skills)
    if total_required == 0:
        coverage_percentage = 0.0
    else:
        coverage_percentage = round((len(matched_skills) / total_required) * 100, 1)

    return {
        "target_role": canonical_role,
        "existing_skills": existing_skills,
        "required_skills": required_skills,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "additional_skills": additional_skills,
        "coverage_percentage": coverage_percentage,
    }
