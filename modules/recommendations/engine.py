
def recommend_courses(skills, interests, courses):
    recommendations = []

    user_skills = [skill.lower().strip() for skill in skills]
    user_interests = [item.lower().strip() for item in interests]

    for course in courses:
        score = 0

        course_skills = [
            skill.lower().strip()
            for skill in course.get("skills", [])
        ]

        course_interests = [
            item.lower().strip()
            for item in course.get("interests", [])
        ]

        # Match user skills
        for skill in user_skills:
            if skill in course_skills:
                score += 2

        # Match user interests
        for interest in user_interests:
            if interest in course_interests:
                score += 3

        # Add matching courses
        if score > 0:
            recommendations.append({
                "course": course["name"],
                "score": score,
                "reason": "Matched with your skills and interests"
            })

    # Return highest-scoring courses first
    return sorted(
        recommendations,
        key=lambda item: item["score"],
        reverse=True
    )
