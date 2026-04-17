import json
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import CountVectorizer

def recommend_tutors(skill, email, top_n=5):
    try:
        with open("users_dataset.json", "r") as f:
            data = json.load(f)
    except FileNotFoundError:
        return [{"error": "Dataset not found"}]

    requesting_user = next((u for u in data if u["email"] == email), None)
    if not requesting_user:
        return [{"error": "User not found in dataset"}]

    potential_tutors = [u for u in data if skill in u["skills_can_teach"] and u["email"] != email]
    if not potential_tutors:
        return [{"error": "No tutors found for this skill"}]

    vectorizer = CountVectorizer().fit_transform(
        [" ".join(u["skills_can_teach"]) for u in potential_tutors]
    )
    similarity = cosine_similarity(vectorizer)

    results = []
    for i, tutor in enumerate(potential_tutors):
        results.append({
            "name": tutor["name"],
            "email": tutor["email"],
            "skills_can_teach": tutor["skills_can_teach"],
            "rating": tutor["rating"],
            "similarity_score": round(similarity[i].mean(), 2)
        })

    return sorted(results, key=lambda x: x["similarity_score"], reverse=True)[:top_n]
