"""Curated learning resource catalog for Module 3: Learning Recommendations.

Every entry keeps the ``name``, ``skills``, and ``interests`` keys required by
``modules.recommendations.engine.recommend_courses`` while adding metadata for
the Skill Bridge UI and Skill Gap integration.
"""

from __future__ import annotations

from typing import Any

COURSE_CATALOG: list[dict[str, Any]] = [
    {
        "name": "Python Programming Foundations",
        "skills": ["Python", "Object-Oriented Programming", "Problem Solving"],
        "interests": ["Software Development", "Backend Engineering", "AI"],
        "category": "Programming",
        "level": "Beginner",
        "provider": "Skill Bridge Academy",
        "duration": "6 weeks",
        "description": "Master Python syntax, data structures, OOP principles, and practical problem-solving patterns.",
        "url": "https://docs.python.org/3/tutorial/",
    },
    {
        "name": "SQL & Relational Databases",
        "skills": ["SQL", "Data Cleaning"],
        "interests": ["Data Analytics", "Data Science", "Backend Engineering"],
        "category": "Data",
        "level": "Beginner",
        "provider": "Skill Bridge Academy",
        "duration": "4 weeks",
        "description": "Write analytical queries, joins, aggregations, and schema designs for real-world datasets.",
        "url": "https://www.sqltutorial.org/",
    },
    {
        "name": "Excel & Business Analytics",
        "skills": ["Excel", "Data Cleaning", "Communication"],
        "interests": ["Analytics", "Business Intelligence"],
        "category": "Analytics",
        "level": "Beginner",
        "provider": "Skill Bridge Academy",
        "duration": "3 weeks",
        "description": "Use formulas, pivot tables, data cleaning workflows, and storytelling charts for reporting.",
        "url": "https://support.microsoft.com/en-us/excel",
    },
    {
        "name": "Statistics & Experimentation",
        "skills": ["Statistics", "Experimentation", "Linear Algebra"],
        "interests": ["Data Science", "Analytics", "Artificial Intelligence"],
        "category": "Data Science",
        "level": "Intermediate",
        "provider": "Skill Bridge Academy",
        "duration": "5 weeks",
        "description": "Build intuition in probability, hypothesis testing, A/B experimentation, and core linear algebra.",
        "url": "https://www.khanacademy.org/math/statistics-probability",
    },
    {
        "name": "Data Visualization & Power BI",
        "skills": ["Data Visualization", "Power BI", "Communication"],
        "interests": ["Analytics", "Business Intelligence", "Data Science"],
        "category": "Analytics",
        "level": "Intermediate",
        "provider": "Skill Bridge Academy",
        "duration": "4 weeks",
        "description": "Design executive dashboards, interactive reports, and clear visual narratives in Power BI.",
        "url": "https://learn.microsoft.com/en-us/power-bi/",
    },
    {
        "name": "Pandas & Feature Engineering",
        "skills": ["Pandas", "Data Cleaning", "Feature Engineering", "Python"],
        "interests": ["Data Science", "Analytics", "Machine Learning"],
        "category": "Data Science",
        "level": "Intermediate",
        "provider": "Skill Bridge Academy",
        "duration": "5 weeks",
        "description": "Transform messy datasets into clean, model-ready features with Pandas and Python pipelines.",
        "url": "https://pandas.pydata.org/docs/getting_started/index.html",
    },
    {
        "name": "Machine Learning Essentials",
        "skills": ["Machine Learning", "Python", "Statistics", "Feature Engineering"],
        "interests": ["AI", "Artificial Intelligence", "Machine Learning", "Data Science"],
        "category": "Artificial Intelligence",
        "level": "Intermediate",
        "provider": "Skill Bridge Academy",
        "duration": "8 weeks",
        "description": "Train, evaluate, and tune supervised and unsupervised learning models on tabular datasets.",
        "url": "https://scikit-learn.org/stable/user_guide.html",
    },
    {
        "name": "Deep Learning & PyTorch",
        "skills": ["Deep Learning", "PyTorch", "Linear Algebra", "Python"],
        "interests": ["AI", "Artificial Intelligence", "Machine Learning"],
        "category": "Artificial Intelligence",
        "level": "Advanced",
        "provider": "Skill Bridge Academy",
        "duration": "8 weeks",
        "description": "Build neural networks, training loops, and GPU-ready deep learning models using PyTorch.",
        "url": "https://pytorch.org/tutorials/",
    },
    {
        "name": "Natural Language Processing (NLP)",
        "skills": ["Natural Language Processing", "Deep Learning", "PyTorch", "Python"],
        "interests": ["AI", "Artificial Intelligence", "Language Models"],
        "category": "Artificial Intelligence",
        "level": "Advanced",
        "provider": "Skill Bridge Academy",
        "duration": "6 weeks",
        "description": "Apply tokenization, embeddings, sequence models, and transformers to text analytics tasks.",
        "url": "https://huggingface.co/learn",
    },
    {
        "name": "Modern Web Development (HTML, CSS & JS)",
        "skills": ["HTML", "CSS", "JavaScript", "Responsive Design"],
        "interests": ["Web Development", "Web Engineering", "Frontend"],
        "category": "Web Engineering",
        "level": "Beginner",
        "provider": "Skill Bridge Academy",
        "duration": "6 weeks",
        "description": "Create accessible, responsive, interactive web interfaces from scratch using modern standards.",
        "url": "https://developer.mozilla.org/en-US/docs/Learn",
    },
    {
        "name": "React & Frontend Architecture",
        "skills": ["React", "JavaScript", "REST APIs", "Responsive Design"],
        "interests": ["Web Development", "Web Engineering", "Frontend"],
        "category": "Web Engineering",
        "level": "Intermediate",
        "provider": "Skill Bridge Academy",
        "duration": "6 weeks",
        "description": "Develop component-driven single-page applications connected to RESTful backend APIs.",
        "url": "https://react.dev/learn",
    },
    {
        "name": "Flask Backend & REST APIs",
        "skills": ["Flask", "REST APIs", "Python", "SQL", "Unit Testing"],
        "interests": ["Backend Engineering", "Web Development", "Software Development"],
        "category": "Backend Engineering",
        "level": "Intermediate",
        "provider": "Skill Bridge Academy",
        "duration": "5 weeks",
        "description": "Build modular Flask Blueprints, REST endpoints, database integrations, and automated unit tests.",
        "url": "https://flask.palletsprojects.com/",
    },
    {
        "name": "Git & Software Testing Workflows",
        "skills": ["Git", "Unit Testing", "Problem Solving"],
        "interests": ["Software Development", "Backend Engineering", "Web Engineering"],
        "category": "Engineering Practices",
        "level": "Beginner",
        "provider": "Skill Bridge Academy",
        "duration": "3 weeks",
        "description": "Collaborate cleanly using Git branches, pull requests, and reliable Python unit testing.",
        "url": "https://git-scm.com/doc",
    },
]


def get_course_catalog() -> list[dict[str, Any]]:
    """Return a copy of the curated learning resource catalog."""
    return [
        {
            **course,
            "skills": list(course["skills"]),
            "interests": list(course["interests"]),
        }
        for course in COURSE_CATALOG
    ]


def get_available_interests() -> list[str]:
    """Return sorted unique interest tags present in the catalog."""
    seen: dict[str, str] = {}
    for course in COURSE_CATALOG:
        for interest in course.get("interests", []):
            key = interest.strip().lower()
            if key and key not in seen:
                seen[key] = interest.strip()
    return sorted(seen.values())
