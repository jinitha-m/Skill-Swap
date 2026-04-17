from rest_framework.decorators import api_view
from rest_framework.response import Response
from AI_model.semantic import normalize_query_to_skills, fallback_synonyms, MODEL as SB_MODEL
from AI_model.candidate import recommend_tutors_by_skill
from AI_model.sentiment import compute_sentiment_score
import joblib, numpy as np, os
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import util
import json


MODEL_FILE = os.path.join(os.path.dirname(__file__),'model','ranking_model.joblib')
RANKER = joblib.load(MODEL_FILE) if os.path.exists(MODEL_FILE) else None

@api_view(['POST'])
def recommend(request):
    email = request.data.get('email')
    query = request.data.get('query','')
    top_n = int(request.data.get('top_n',5))
    if not email or not query:
        return Response({"error":"email and query required"}, status=400)

    selected_skills, ranked = normalize_query_to_skills(query)
    if not selected_skills:
        # fallback response
        suggestions = [{"skill":s,"score":sc} for s,sc in ranked[:5]]
        return Response({"fallback": suggestions})

    # pick top canonical skill for now
    skill = selected_skills[0]
    candidates = recommend_tutors_by_skill(skill, top_k=50)  # base pool
    if not candidates:
        return Response({"total_candidates":0,"tutors":[]})

    # compute semantic similarity between query and each tutor's teach-skills
    q_emb = SB_MODEL.encode(query, convert_to_tensor=True)
    # For each tutor build features
    rows=[]
    for t in candidates:
        tutor_text = " ".join(t.get("skills_can_teach",[]))
        tutor_emb = SB_MODEL.encode(tutor_text, convert_to_tensor=True)
        sem_sim = float(util.cos_sim(q_emb, tutor_emb)[0])

        # normalize / defaults
        st_score = t.get("skill_test_score",0)/100.0
        rating_norm = t.get("rating",0)/5.0
        sentiment = compute_sentiment_score(t.get("feedback_texts",[]))
        activity = t.get("activity_score",0)
        experience_norm = min(1.0, t.get("experience",0)/10.0)
        department_match = 1 if False else 0
        availability_match = 1 if True else 0
        profile_comp = t.get("profile_completeness",0)

        feat = [sem_sim, st_score, rating_norm, activity, sentiment, experience_norm, department_match, availability_match, profile_comp]
        rows.append((t,feat,sem_sim))

    X = np.array([r[1] for r in rows])
    if RANKER is not None:
        probs = RANKER.predict_proba(X)[:,1]
    else:
        probs = np.array([0.5]*len(rows))

    out=[]
    for (t,feat,sem_sim),p in zip(rows,probs):
        final_score = 0.7*p + 0.3*sem_sim
        reasons=[]
        if t.get("skill_test_score",0)>=85: reasons.append("High skill test score")
        if t.get("rating",0)>=4.3: reasons.append("High rating")
        if np.mean([1 if s else 0 for s in t.get("feedback_texts",[])])>0: pass
        confidence = "High" if final_score>0.9 else ("Medium" if final_score>0.75 else "Low")
        out.append({"tutor_id":t["tutor_id"],"name":t["name"],"email":t["email"],"skills_can_teach":t["skills_can_teach"],"final_score":round(float(final_score),3),"reason":reasons,"confidence":confidence})
    out_sorted = sorted(out, key=lambda x: x["final_score"], reverse=True)
    return Response({"total_candidates":len(out_sorted),"tutors":out_sorted[:top_n]})



@api_view(['GET'])
def get_skills(request):
    """
    Return the list of canonical skills for frontend dropdown/search suggestion.
    """
    dataset_path = os.path.join(os.path.dirname(__file__), 'dataset', 'canonical_skills.json')
    if not os.path.exists(dataset_path):
        return Response({"error": "canonical_skills.json not found"}, status=404)
    
    with open(dataset_path, 'r', encoding='utf-8') as f:
        skills = json.load(f)
    return Response({"skills": skills})
