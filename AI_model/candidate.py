import json, os

DATA = os.path.join(os.path.dirname(__file__),'dataset','users_dataset.json')

def _load_users():
    with open(DATA,'r',encoding='utf8') as f:
        return json.load(f)

def recommend_tutors_by_skill(skill, top_k=20):
    users = _load_users()
    tutors = []
    for u in users:
        if skill in u.get("skills_can_teach", []):
            tutors.append({
                "tutor_id": u.get("user_id", u.get("email")),
                "name": u.get("name"),
                "email": u.get("email"),
                "skills_can_teach": u.get("skills_can_teach", []),
                "skill_test_score": u.get("skill_tests", {}).get(skill, {}).get("score", 0),
                "rating": u.get("rating", 0),
                "activity_score": u.get("activity_score", 0),
                "experience": u.get("experience", 0),
                "department": u.get("department",""),
                "preferred_mode": u.get("preferred_mode","online"),
                "feedback_texts": u.get("feedback_texts", [])
            })
    return tutors[:top_k]
