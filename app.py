
from flask import Flask, request, jsonify
from modules.recommendations.engine import recommend_courses

app = Flask(__name__)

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


@app.route("/")
def home():
    return jsonify({
        "message": "Welcome to Skill Bridge",
        "status": "Application running"
    })


@app.route("/recommend", methods=["POST"])
def recommend():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Valid JSON input required"}), 400

    skills = data.get("skills", [])
    interests = data.get("interests", [])

    if not isinstance(skills, list) or not isinstance(interests, list):
        return jsonify({"error": "Skills and interests must be lists"}), 400

    results = recommend_courses(skills, interests, courses)

    return jsonify({"recommendations": results})


if __name__ == "__main__":
    app.run(debug=True)
