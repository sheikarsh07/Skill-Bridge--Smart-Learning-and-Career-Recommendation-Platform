
from flask import Flask, request, jsonify, redirect, url_for

from modules.recommendations.engine import recommend_courses
from modules.skill_gap import skill_gap_bp


courses = [
    {
        "name": "Python Programming",
        "skills": ["Python", "Programming"],
        "interests": ["Software Development", "AI"]
    },
    {
        "name": "Data Science",
        "skills": ["Python", "SQL", "Statistics"],
        "interests": ["Data Science", "Machine Learning"]
    },
    {
        "name": "Web Development",
        "skills": ["HTML", "CSS", "JavaScript"],
        "interests": ["Web Development"]
    },
    {
        "name": "Machine Learning",
        "skills": ["Python", "Statistics"],
        "interests": ["AI", "Machine Learning"]
    }
]


def create_app():
    app = Flask(__name__)

    # Register Skill Gap Analysis module
    app.register_blueprint(skill_gap_bp)

    # Home page redirects to Skill Gap dashboard
    @app.route("/")
    def home():
        return redirect(url_for("skill_gap.skill_gap_page"))

    # Health check endpoint
    @app.route("/health")
    def health():
        return jsonify({
            "status": "ok",
            "module": "skill_gap"
        }), 200

    # Overall platform status
    @app.route("/api/status")
    def platform_status():
        return jsonify({
            "message": "Welcome to Skill Bridge",
            "status": "Application running",
            "modules": [
                "Course Recommendations",
                "Skill Gap Analysis"
            ]
        })

    # Course recommendation API
    @app.route("/recommend", methods=["POST"])
    def recommend():
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({
                "error": "Valid JSON input required"
            }), 400

        skills = data.get("skills", [])
        interests = data.get("interests", [])

        if not isinstance(skills, list) or not isinstance(interests, list):
            return jsonify({
                "error": "Skills and interests must be lists"
            }), 400

        if not all(isinstance(item, str) for item in skills + interests):
            return jsonify({
                "error": "Skills and interests must contain strings"
            }), 400

        results = recommend_courses(skills, interests, courses)

        return jsonify({
            "recommendations": results
        })

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
