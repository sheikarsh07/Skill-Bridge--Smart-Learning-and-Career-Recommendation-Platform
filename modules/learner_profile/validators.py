"""Input validation rules for the Learner Profile Management module.

Keeping validation in its own file keeps route handlers short, readable,
and easy to reuse or test independently.
"""

from datetime import datetime
import re

from .constants import EDUCATION_LEVELS, TARGET_CAREERS, YEARS_OF_STUDY

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_ALLOWED_REGEX = re.compile(r"^[0-9\s\+\-\(\)]+$")
SKILL_ALLOWED_REGEX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9\s\+\#\.\-/\(\)&]*$")
MONTH_REGEX = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
DATE_REGEX = re.compile(r"^\d{4}-\d{2}-\d{2}$")
POSITIVE_INT_REGEX = re.compile(r"^[1-9]\d*$")


def _lookup_canonical(value, allowed_values):
    """Match a string case-insensitively and return the canonical option."""
    lowered = value.lower()
    for option in allowed_values:
        if option.lower() == lowered:
            return option
    return None


def _read_optional_text(payload, field_name, errors, max_length=None):
    """Read an optional string field, stripping whitespace.

    Returns None when the field is missing or empty.
    Records an error if the value is not a string or exceeds max_length.
    """
    raw = payload.get(field_name)
    if raw is None:
        return None
    if not isinstance(raw, str):
        errors[field_name] = f"{field_name} must be text."
        return None

    cleaned = raw.strip()
    if not cleaned:
        return None
    if max_length and len(cleaned) > max_length:
        errors[field_name] = f"{field_name} must be {max_length} characters or fewer."
        return None
    return cleaned


def validate_positive_id(raw_id, label="ID"):
    """Validate that a route ID is a positive whole number (1, 2, 3, ...)."""
    if isinstance(raw_id, bool):
        return None, f"{label} must be a positive whole number."
    if isinstance(raw_id, int):
        if raw_id > 0:
            return raw_id, None
        return None, f"{label} must be a positive whole number."
    if isinstance(raw_id, str) and POSITIVE_INT_REGEX.match(raw_id.strip()):
        return int(raw_id.strip()), None
    return None, f"{label} must be a positive whole number."


def validate_learner_payload(payload):
    """Validate learner registration or profile-update JSON data.

    Returns (cleaned_data, errors_dict).
    If errors_dict is empty, cleaned_data is safe to pass directly to db.py.
    """
    errors = {}
    cleaned = {}

    # 1. Full Name (required)
    raw_name = payload.get("full_name")
    if not isinstance(raw_name, str) or not raw_name.strip():
        errors["full_name"] = "Student name is required."
    else:
        name = raw_name.strip()
        if len(name) < 2:
            errors["full_name"] = "Student name must be at least 2 characters."
        elif len(name) > 100:
            errors["full_name"] = "Student name must be 100 characters or fewer."
        elif not re.search(r"[A-Za-z]", name):
            errors["full_name"] = "Student name must contain letters."
        else:
            cleaned["full_name"] = name

    # 2. Email Address (required, valid format, normalized to lowercase)
    raw_email = payload.get("email")
    if not isinstance(raw_email, str) or not raw_email.strip():
        errors["email"] = "Email address is required."
    else:
        email = raw_email.strip().lower()
        if len(email) > 254 or not EMAIL_REGEX.match(email):
            errors["email"] = "Please provide a valid email address."
        else:
            cleaned["email"] = email

    # 3. Phone Number (optional)
    phone = _read_optional_text(payload, "phone", errors, max_length=25)
    if phone is not None:
        digits_only = re.sub(r"\D", "", phone)
        if not PHONE_ALLOWED_REGEX.match(phone) or not (7 <= len(digits_only) <= 15):
            errors["phone"] = (
                "Phone number must contain 7 to 15 digits (spaces, +, -, parentheses allowed)."
            )
    cleaned["phone"] = phone

    # 4. Education Level (optional, must match allowed options if provided)
    education = _read_optional_text(payload, "education_level", errors, max_length=60)
    if education is not None:
        canonical_edu = _lookup_canonical(education, EDUCATION_LEVELS)
        if canonical_edu is None:
            errors["education_level"] = (
                "Choose a valid education level: " + ", ".join(EDUCATION_LEVELS) + "."
            )
        else:
            cleaned["education_level"] = canonical_edu
    else:
        cleaned["education_level"] = None

    # 5. Institution / College Name (optional)
    cleaned["institution"] = _read_optional_text(
        payload, "institution", errors, max_length=150
    )

    # 6. Year of Study (optional, must match allowed options if provided)
    year = _read_optional_text(payload, "year_of_study", errors, max_length=60)
    if year is not None:
        canonical_year = _lookup_canonical(year, YEARS_OF_STUDY)
        if canonical_year is None:
            errors["year_of_study"] = (
                "Choose a valid year of study: " + ", ".join(YEARS_OF_STUDY) + "."
            )
        else:
            cleaned["year_of_study"] = canonical_year
    else:
        cleaned["year_of_study"] = None

    # 7. Target Career (required, must match allowed options)
    raw_career = payload.get("target_career")
    if not isinstance(raw_career, str) or not raw_career.strip():
        errors["target_career"] = "Target career is required."
    else:
        canonical_career = _lookup_canonical(raw_career.strip(), TARGET_CAREERS)
        if canonical_career is None:
            errors["target_career"] = (
                "Choose a valid target career: " + ", ".join(TARGET_CAREERS) + "."
            )
        else:
            cleaned["target_career"] = canonical_career

    return cleaned, errors


def validate_skill_payload(payload):
    """Validate incoming data for adding a skill."""
    errors = {}
    cleaned = {}

    raw_skill = payload.get("skill_name")
    if not isinstance(raw_skill, str) or not raw_skill.strip():
        errors["skill_name"] = "Skill name is required."
    else:
        skill = " ".join(raw_skill.strip().split())  # Collapse repeated spaces
        if len(skill) > 60:
            errors["skill_name"] = "Skill name must be 60 characters or fewer."
        elif not SKILL_ALLOWED_REGEX.match(skill):
            errors["skill_name"] = (
                "Skill name contains invalid characters. "
                "Examples: Python, SQL, C++, C#, Node.js, HTML/CSS."
            )
        else:
            cleaned["skill_name"] = skill

    return cleaned, errors


def validate_course_payload(payload):
    """Validate incoming data for adding a completed course."""
    errors = {}
    cleaned = {}

    raw_course = payload.get("course_name")
    if not isinstance(raw_course, str) or not raw_course.strip():
        errors["course_name"] = "Course name is required."
    else:
        course = " ".join(raw_course.strip().split())
        if len(course) < 2:
            errors["course_name"] = "Course name must be at least 2 characters."
        elif len(course) > 150:
            errors["course_name"] = "Course name must be 150 characters or fewer."
        elif not re.search(r"[A-Za-z0-9]", course):
            errors["course_name"] = "Course name must contain letters or numbers."
        else:
            cleaned["course_name"] = course

    cleaned["provider"] = _read_optional_text(payload, "provider", errors, max_length=100)

    completed_on = _read_optional_text(payload, "completed_on", errors, max_length=20)
    if completed_on is not None:
        if MONTH_REGEX.match(completed_on):
            cleaned["completed_on"] = completed_on
        elif DATE_REGEX.match(completed_on):
            try:
                datetime.strptime(completed_on, "%Y-%m-%d")
            except ValueError:
                errors["completed_on"] = "completed_on is not a valid calendar date."
            else:
                cleaned["completed_on"] = completed_on
        else:
            errors["completed_on"] = "Use YYYY-MM or YYYY-MM-DD format for completed_on."
    else:
        cleaned["completed_on"] = None

    return cleaned, errors
