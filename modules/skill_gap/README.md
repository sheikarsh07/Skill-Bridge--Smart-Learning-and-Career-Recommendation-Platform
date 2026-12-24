# Module 2: Skill Gap Analysis

Part of the **Smart Learning Management & Skill Recommendation Platform (SkillBridge)**.

This module compares a learner's existing skills against realistic entry-level requirements for their chosen career role, calculates their skill coverage percentage, and clearly separates **matched**, **missing**, and **additional** skills.

It is intentionally self-contained, beginner-friendly, dependency-light (only **Flask**), and ready to plug into the 4-member team's final Flask application.

---

## Folder Structure

```text
modules/
    __init__.py
    skill_gap/
        __init__.py         # Clean public exports (analyze_skill_gap, skill_gap_bp)
        career_data.py      # Single source of truth for careers & required skills
        analysis.py         # Pure Python skill gap engine (no Flask dependency)
        routes.py           # Flask Blueprint routes (UI + JSON API)
        README.md           # This documentation
templates/
    skill_gap.html          # Responsive SaaS dashboard template
static/
    css/
        skill_gap.css       # Modern custom CSS (no external CDN required)
    js/
        skill_gap.js        # Interactive tag input, career switcher & API calls
tests/
    test_skill_gap.py       # Unit and route integration tests
app.py                      # Minimal standalone runner for independent testing
requirements.txt            # Minimal Flask dependency
```

---

## Included Career Roles

Predefined inside [`modules/skill_gap/career_data.py`](career_data.py):

- **Data Analyst** (8 skills): Python, SQL, Excel, Statistics, Data Visualization, Power BI, Data Cleaning, Communication
- **AI Engineer** (8 skills): Python, Machine Learning, Deep Learning, Linear Algebra, Statistics, PyTorch, Natural Language Processing, Git
- **Web Developer** (8 skills): HTML, CSS, JavaScript, React, Git, REST APIs, Responsive Design, SQL
- **Python Developer** (8 skills): Python, Object-Oriented Programming, SQL, Flask, REST APIs, Git, Unit Testing, Problem Solving
- **Data Scientist** (8 skills): Python, SQL, Statistics, Machine Learning, Pandas, Data Visualization, Feature Engineering, Experimentation

To add a new career or update skills, edit **only** `CAREER_SKILLS` in `career_data.py` (and optionally `CAREER_METADATA` for its UI description).

---

## How to Run Independently

1. Install the dependency:
   ```bash
   pip install -r requirements.txt
   ```
2. Start the Flask app:
   ```bash
   python app.py
   ```
3. Open your browser at:
   ```text
   http://localhost:5000/skill-gap
   ```

---

## How to Run Tests

```bash
python -m unittest discover -s tests -v
```

---

## How Other Team Modules Can Integrate

### Option 1: Direct Python Import (Recommended for Backend Modules)

`analysis.py` does **not** depend on Flask, so any module (Learner Profile, Recommendations, Progress Tracking) can import and call it directly:

```python
from modules.skill_gap import analyze_skill_gap

result = analyze_skill_gap(
    learner_skills=["python", "SQL", "sql", "Statistics", "Power BI", "Docker"],
    target_role="Data Analyst",
)
print(result)
```

#### Sample Output

```json
{
  "target_role": "Data Analyst",
  "existing_skills": ["Python", "SQL", "Statistics", "Power BI", "Docker"],
  "required_skills": [
    "Python",
    "SQL",
    "Excel",
    "Statistics",
    "Data Visualization",
    "Power BI",
    "Data Cleaning",
    "Communication"
  ],
  "matched_skills": ["Python", "SQL", "Statistics", "Power BI"],
  "missing_skills": ["Excel", "Data Visualization", "Data Cleaning", "Communication"],
  "additional_skills": ["Docker"],
  "coverage_percentage": 50.0
}
```

> **Formula:** `Skill Coverage = (Matched Skills / Total Required Skills) × 100`

### Option 2: Register the Flask Blueprint (Full Web App Integration)

In the team's main `app.py`:

```python
from modules.skill_gap import skill_gap_bp

app.register_blueprint(skill_gap_bp)
```

This adds three non-conflicting routes:

| Method | Route | Purpose |
| ------ | ----- | ------- |
| `GET` | `/skill-gap` | Interactive dashboard page (supports optional `?role=...&skills=...`) |
| `GET` | `/api/skill-gap/careers` | JSON list of careers and required skills |
| `POST` | `/api/skill-gap/analyze` | JSON API comparing learner skills vs target role |

#### Sample API Request (`POST /api/skill-gap/analyze`)

```json
{
  "target_role": "Data Analyst",
  "learner_skills": ["Python", "SQL", "Docker"]
}
```

---

## Docker Compatibility

- Uses relative paths and Flask's standard `url_for('static', ...)` / `render_template(...)`.
- No external APIs, secrets, database files, or CDN dependencies required.
- Standalone `app.py` honors `PORT`, `FLASK_HOST`, and `FLASK_DEBUG` environment variables.

---

## GitHub Workflow (Branch: `feature/skill-gap`)

```bash
git init                                    # Only if repo is not initialized yet
git checkout -b feature/skill-gap           # Create your feature branch
git status                                  # Review files before staging
git add modules/ templates/ static/ tests/ app.py requirements.txt .gitignore
git commit -m "Add Skill Gap Analysis module (Module 2)"
git push -u origin feature/skill-gap        # Push after adding your remote origin
```
