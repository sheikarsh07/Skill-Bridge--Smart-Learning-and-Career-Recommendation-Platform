"""Career roles and required entry-level skills database.

This file is the single source of truth for all career roles and their
required skills across the Skill Gap Analysis module.

How to add a new career:
    1. Add a new key-value pair to ``CAREER_SKILLS`` with a list of realistic
       entry-level skill names.
    2. Optionally add a short description and category in ``CAREER_METADATA``.
"""

# Core dictionary mapping each target career role to its required skills.
# Easy to read, extend, and maintain without modifying business logic.
CAREER_SKILLS = {
    "Data Analyst": [
        "Python",
        "SQL",
        "Excel",
        "Statistics",
        "Data Visualization",
        "Power BI",
        "Data Cleaning",
        "Communication",
    ],
    "AI Engineer": [
        "Python",
        "Machine Learning",
        "Deep Learning",
        "Linear Algebra",
        "Statistics",
        "PyTorch",
        "Natural Language Processing",
        "Git",
    ],
    "Web Developer": [
        "HTML",
        "CSS",
        "JavaScript",
        "React",
        "Git",
        "REST APIs",
        "Responsive Design",
        "SQL",
    ],
    "Python Developer": [
        "Python",
        "Object-Oriented Programming",
        "SQL",
        "Flask",
        "REST APIs",
        "Git",
        "Unit Testing",
        "Problem Solving",
    ],
    "Data Scientist": [
        "Python",
        "SQL",
        "Statistics",
        "Machine Learning",
        "Pandas",
        "Data Visualization",
        "Feature Engineering",
        "Experimentation",
    ],
}

# Optional display metadata used by the UI dashboard.
# Skill lists are never duplicated here; they always come from CAREER_SKILLS.
CAREER_METADATA = {
    "Data Analyst": {
        "category": "Analytics",
        "description": "Transform raw data into actionable business insights, dashboards, and clear reports.",
    },
    "AI Engineer": {
        "category": "Artificial Intelligence",
        "description": "Build, train, and deploy machine learning and deep learning models for real-world apps.",
    },
    "Web Developer": {
        "category": "Web Engineering",
        "description": "Design and build responsive, interactive websites and full-stack web applications.",
    },
    "Python Developer": {
        "category": "Backend Engineering",
        "description": "Develop clean, maintainable backend services, APIs, and automation tools in Python.",
    },
    "Data Scientist": {
        "category": "Data Science",
        "description": "Apply statistical modeling and machine learning to discover patterns and drive predictions.",
    },
}


def get_all_careers():
    """Return a list of all available career role names."""
    return list(CAREER_SKILLS.keys())


def resolve_career_name(target_role):
    """Return the canonical career role name using case-insensitive matching.

    Returns ``None`` if ``target_role`` is empty, not a string, or not found.
    """
    if not isinstance(target_role, str):
        return None

    cleaned_role = " ".join(target_role.strip().split()).lower()
    if not cleaned_role:
        return None

    for role_name in CAREER_SKILLS:
        if role_name.lower() == cleaned_role:
            return role_name

    return None


def get_required_skills(target_role):
    """Return a copy of the required skills list for ``target_role``.

    Returns ``None`` if the career role does not exist.
    """
    canonical_name = resolve_career_name(target_role)
    if canonical_name is None:
        return None

    return list(CAREER_SKILLS[canonical_name])


def get_career_catalog():
    """Return career details combined with their required skills for the UI/API."""
    catalog = []
    for role_name, skills in CAREER_SKILLS.items():
        metadata = CAREER_METADATA.get(role_name, {})
        catalog.append(
            {
                "name": role_name,
                "category": metadata.get("category", "Technology"),
                "description": metadata.get(
                    "description",
                    f"Core entry-level skills required to succeed as a {role_name}.",
                ),
                "required_skills": list(skills),
                "skill_count": len(skills),
            }
        )
    return catalog
