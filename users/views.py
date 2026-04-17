import uuid, time, os, random, smtplib, hashlib
from email.message import EmailMessage
from rest_framework.decorators import api_view
from rest_framework.response import Response
from backend.db import users_collection
from passlib.hash import bcrypt

OTP_TTL = 10*60  # seconds

def send_otp_email(to_email, otp):
    msg = EmailMessage()
    msg.set_content(f"Your SkillSwap OTP: {otp}")
    msg['Subject'] = "SkillSwap OTP"
    msg['From'] = os.getenv("OTP_SENDER")
    msg['To'] = to_email
    with smtplib.SMTP(os.getenv("SMTP_HOST"), int(os.getenv("SMTP_PORT"))) as s:
        s.starttls()
        s.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD"))
        s.send_message(msg)

@api_view(['POST'])
def signup(request):
    data = request.data
    email = data.get("email","").strip().lower()
    if not email.endswith("@vvce.ac.in"):
        return Response({"error":"Only @vvce.ac.in allowed"}, status=400)
    if users_collection.find_one({"email": email}):
        return Response({"error":"User exists"}, status=400)
    u = {
        "user_id": str(uuid.uuid4()),
        "name": data.get("name",""),
        "email": email,
        "password_hash": bcrypt.hash(data.get("password","")),
        "department": data.get("department",""),
        "year_of_study": data.get("year_of_study"),
        "skills_can_teach": data.get("skills_can_teach", []),
        "skills_want_to_learn": data.get("skills_want_to_learn", []),
        "rating": 0,
        "activity_score": 0,
        "feedback_texts": [],
        "skill_tests": {},
        "sentiment_score": 0,
        "experience": 0,
        "preferred_mode": data.get("preferred_mode","online"),
        "profile_completeness": 0.0,
        "is_verified": False,
    }
    otp = f"{random.randint(100000,999999)}"
    u["otp"] = otp
    u["otp_expiry"] = int(time.time()) + OTP_TTL
    users_collection.insert_one(u)
    try:
        send_otp_email(email, otp)
    except Exception as e:
        # log, but still allow manual verify later
        return Response({"warning":"OTP send failed, check SMTP settings","detail":str(e)}, status=500)
    return Response({"message":"OTP sent. Verify to activate account."})

@api_view(['POST'])
def verify_otp(request):
    email = request.data.get("email","").lower()
    otp = request.data.get("otp")
    user = users_collection.find_one({"email":email})
    if not user: return Response({"error":"No user"}, status=404)
    if user.get("otp") == otp and user.get("otp_expiry",0) > int(time.time()):
        users_collection.update_one({"email":email},{"$set":{"is_verified":True}, "$unset":{"otp": "", "otp_expiry":""}})
        return Response({"message":"Verified"})
    return Response({"error":"Invalid or expired OTP"}, status=400)


@api_view(['POST'])
def add_user(request):
    data = request.data

    # Basic validation
    required_fields = ["name", "email"]
    for f in required_fields:
        if f not in data or not data[f]:
            return Response({"error": f"{f} is required"}, status=400)

    # Insert user into MongoDB
    users_collection.insert_one(data)
    return Response({"message": "User added successfully!"})

from rest_framework.decorators import api_view
from rest_framework.response import Response
from backend.db import users_collection  # ensure this is your MongoDB client
from AI_model.semantic import normalize_query_to_skills, MODEL as SB_MODEL
from AI_model.candidate import recommend_tutors_by_skill
from sentence_transformers import util
import numpy as np

@api_view(['GET'])
def list_users(request):
    """
    Returns all users from MongoDB.
    """
    users = list(users_collection.find({}, {'_id': 0}))  # remove _id for clean output
    return Response(users)
 
@api_view(['GET'])
def get_profile(request):
    email = request.query_params.get("email","" ).lower()
    if not email:
        return Response({"error":"email required"}, status=400)
    user = users_collection.find_one({"email": email}, {"_id": 0})
    if not user:
        return Response({"error":"User not found"}, status=404)
    return Response(user)

@api_view(['POST'])
def update_profile(request):
    data = request.data
    email = data.get("email","" ).lower()
    if not email:
        return Response({"error":"email required"}, status=400)
    allowed_fields = {
        "name", "department", "year_of_study", "bio", "preferred_mode",
        "skills_can_teach", "skills_want_to_learn", "experience"
    }
    update_doc = {k: v for k, v in data.items() if k in allowed_fields}
    if not update_doc:
        return Response({"error":"no updatable fields provided"}, status=400)
    users_collection.update_one({"email": email}, {"$set": update_doc}, upsert=True)
    user = users_collection.find_one({"email": email}, {"_id": 0})
    return Response(user)

def _get_skill_level(score: int, attempts: int) -> str:
    """Determine skill level based on score and attempts"""
    if score >= 90:
        if attempts == 1:
            return "Expert"
        elif attempts <= 2:
            return "Advanced"
        else:
            return "Intermediate"
    elif score >= 75:
        if attempts <= 2:
            return "Intermediate"
        else:
            return "Beginner"
    elif score >= 60:
        return "Beginner"
    else:
        return "Learning"

def _generate_quiz_for_skill(skill: str, num_q: int = 10, difficulty: int = 1):
    """
    Generate quiz questions with increasing difficulty based on attempt number.
    difficulty: 1 = Beginner, 2 = Intermediate, 3 = Advanced, 4+ = Expert
    """
    # Beginner questions (difficulty 1)
    beginner_templates = [
        (f"What is {skill} primarily used for?", [
            f"Creating and managing {skill.lower()} applications",
            f"Painting and drawing",
            f"Physical exercise",
            f"Cooking recipes"], 0),
        (f"Which statement best describes {skill}?", [
            f"{skill} focuses on core concepts and practical application.",
            f"{skill} is unrelated to computing.",
            f"{skill} only covers syntax with no problem solving.",
            f"{skill} is a physical fitness routine."], 0),
        (f"A common use case of {skill} is:", [
            "Building real-world projects and solving tasks",
            "Painting landscapes",
            "Cooking recipes",
            "Riding bicycles"], 0),
    ]
    
    # Intermediate questions (difficulty 2)
    intermediate_templates = [
        (f"A best practice in {skill} is:", [
            "Writing clear, maintainable solutions",
            "Ignoring errors",
            "Never testing your work",
            "Avoiding documentation"], 0),
        (f"When working with {skill}, you should focus on:", [
            "Code quality, error handling, and best practices",
            "Only making code work, ignoring quality",
            "Copying code without understanding",
            "Avoiding any documentation"], 0),
        (f"In {skill}, what does optimization typically involve?", [
            "Improving performance and efficiency",
            "Making code longer",
            "Adding unnecessary complexity",
            "Ignoring performance"], 0),
    ]
    
    # Advanced questions (difficulty 3)
    advanced_templates = [
        (f"For advanced {skill} development, what is crucial?", [
            "Understanding design patterns and architecture",
            "Only knowing basic syntax",
            "Avoiding advanced concepts",
            "Memorizing without understanding"], 0),
        (f"In {skill}, what does scalability refer to?", [
            "Ability to handle growing workloads efficiently",
            "Making code smaller",
            "Reducing functionality",
            "Simplifying everything"], 0),
        (f"When debugging complex {skill} applications:", [
            "Use systematic approaches and debugging tools",
            "Guess and check randomly",
            "Ignore errors",
            "Start over completely"], 0),
    ]
    
    # Expert questions (difficulty 4+)
    expert_templates = [
        (f"In enterprise-level {skill} development, what's essential?", [
            "System design, security, and maintainability",
            "Only functionality matters",
            "Quick fixes are fine",
            "No planning needed"], 0),
        (f"For expert-level {skill}, you must understand:", [
            "Advanced algorithms, data structures, and system architecture",
            "Only basic concepts",
            "Syntax only",
            "Nothing advanced"], 0),
        (f"Expert {skill} developers focus on:", [
            "Performance optimization, security, and best practices",
            "Only making code work",
            "Ignoring best practices",
            "Quick solutions only"], 0),
    ]
    
    # Select templates based on difficulty
    if difficulty == 1:
        templates = beginner_templates
    elif difficulty == 2:
        templates = beginner_templates + intermediate_templates
    elif difficulty == 3:
        templates = beginner_templates + intermediate_templates + advanced_templates
    else:  # difficulty >= 4
        templates = beginner_templates + intermediate_templates + advanced_templates + expert_templates
    
    # Generate questions
    qs = []
    i = 0
    while len(qs) < num_q:
        t = templates[i % len(templates)]
        qs.append({"question": t[0], "options": t[1], "correct_index": t[2]})
        i += 1
    
    return qs

def _compute_points(email: str, db_user: dict, fallback: int = 0) -> int:
    # Use stored points if available; otherwise derive a stable pseudo-random value 100..1000
    if isinstance(db_user, dict) and isinstance(db_user.get("points"), (int, float)):
        try:
            val = int(db_user.get("points"))
            if 100 <= val <= 1000:
                return val
        except Exception:
            pass
    if email:
        h = hashlib.md5(email.encode("utf-8")).hexdigest()
        val = 100 + (int(h[:6], 16) % 901)  # 100..1000
        return val
    return max(100, min(1000, int(fallback) if fallback else 500))

def _rank_tutors_for_query(query: str, base_candidates: list, target_skill: str, top_n: int = 5):
    q_emb = SB_MODEL.encode(query, convert_to_tensor=True)
    rows = []
    for t in base_candidates:
        tutor_text = " ".join(t.get("skills_can_teach", []))
        tutor_emb = SB_MODEL.encode(tutor_text, convert_to_tensor=True)
        sem_sim = float(util.cos_sim(q_emb, tutor_emb)[0])
        # Fetch latest rating/session score from DB if available
        db_user = users_collection.find_one({"email": t.get("email")}) or {}
        session_score_val = db_user.get("post_session_score", db_user.get("rating", t.get("rating", 0)))
        points_val = _compute_points(t.get("email"), db_user, t.get("points", 0))
        rating = session_score_val / 5.0 if session_score_val else 0
        activity = t.get("activity_score", 0)
        experience = min(1.0, t.get("experience", 0) / 10.0)
        # Skill test score for the target skill (0..100)
        st_score_raw = 0
        try:
            st_score_raw = (db_user.get("skill_tests", {}).get(target_skill, {}) or {}).get("score", 0)
        except Exception:
            st_score_raw = 0
        st_score = min(100, max(0, float(st_score_raw))) / 100.0
        # Simple blend prioritizing cosine similarity, then rating and experience
        # Slightly reward higher points (normalized 100..1000 → 0..1)
        points_norm = (min(1000, max(100, points_val)) - 100) / 900.0
        final_score = 0.52 * sem_sim + 0.18 * st_score + 0.15 * rating + 0.1 * experience + 0.05 * points_norm
        rows.append({
            "tutor_id": t.get("tutor_id"),
            "name": t.get("name"),
            "email": t.get("email"),  # Keep for backend functionality but don't display
            "skills_can_teach": t.get("skills_can_teach", []),  # Keep for backend functionality but don't display
            "sim": float(sem_sim),  # Use sim instead of final_score
            "similarity": float(sem_sim),
            "rating": float(session_score_val or 0),
            "session_score": float(session_score_val or 0),
            "skill_test_score": float(st_score_raw),  # Keep for backend but don't display
            "points": int(points_val),
            "experience": t.get("experience", 0)
        })
    rows_sorted = sorted(rows, key=lambda x: x["similarity"], reverse=True)  # Sort by similarity
    return rows_sorted[:top_n]

@api_view(['POST'])
def recommend_tutors(request):
    email = request.data.get("email", "").lower()
    query = request.data.get("query", "").strip()
    top_n = int(request.data.get("top_n", 5))
    if not email or not query:
        return Response({"error":"email and query required"}, status=400)

    selected_skills, ranked = normalize_query_to_skills(query)
    if not selected_skills:
        suggestions = [{"skill": s, "score": sc} for s, sc in ranked[:5]]
        return Response({"fallback": suggestions})

    target_skill = selected_skills[0]
    base_candidates = recommend_tutors_by_skill(target_skill, top_k=50)
    if not base_candidates:
        return Response({"total_candidates": 0, "tutors": []})

    ranked_tutors = _rank_tutors_for_query(query, base_candidates, target_skill, top_n=top_n)
    return Response({"total_candidates": len(ranked_tutors), "tutors": ranked_tutors})

@api_view(['POST'])
def assign_top_tutor(request):
    email = request.data.get("email", "").lower()
    query = request.data.get("query", "").strip()
    if not email or not query:
        return Response({"error":"email and query required"}, status=400)

    selected_skills, ranked = normalize_query_to_skills(query)
    if not selected_skills:
        return Response({"error":"no matching skills for query"}, status=400)
    target_skill = selected_skills[0]
    base_candidates = recommend_tutors_by_skill(target_skill, top_k=50)
    if not base_candidates:
        return Response({"error":"no tutors available"}, status=404)
    ranked_tutors = _rank_tutors_for_query(query, base_candidates, target_skill, top_n=1)
    top_choice = ranked_tutors[0]

    # Store assignment on the learner profile
    users_collection.update_one(
        {"email": email},
        {"$push": {"assigned_tutors": {
            "skill": target_skill,
            "query": query,
            "tutor_email": top_choice["email"],
            "tutor_name": top_choice["name"],
            "score": top_choice["final_score"]
        }}},
        upsert=True
    )
    return Response({"assigned": top_choice, "skill": target_skill})

@api_view(['POST'])
def generate_skill_test(request):
    email = (request.data.get("email") or "").lower()
    skill = (request.data.get("skill") or "").strip()
    if not email or not skill:
        return Response({"error":"email and skill required"}, status=400)
    
    # Get existing test data for THIS SPECIFIC SKILL to determine attempt number
    user = users_collection.find_one({"email": email}) or {}
    skill_tests = user.get("skill_tests", {})
    
    # Get attempts for THIS SPECIFIC SKILL only (not overall)
    skill_data = skill_tests.get(skill, {})
    attempts = skill_data.get("attempts", 0)  # This is per-skill attempts
    
    # Calculate difficulty based on THIS skill's attempts
    difficulty = min(attempts + 1, 5)  # Difficulty increases with attempts for this skill, max 5
    
    qs = _generate_quiz_for_skill(skill, num_q=10, difficulty=difficulty)
    
    # Increment attempt count for THIS SPECIFIC SKILL when test is generated
    new_attempts = attempts + 1
    users_collection.update_one(
        {"email": email},
        {"$set": {
            f"skill_tests.{skill}.attempts": new_attempts,
            f"skill_tests.{skill}.last_test_generated": int(time.time())
        }},
        upsert=True
    )
    
    return Response({
        "email": email,
        "skill": skill,
        "attempt": new_attempts,
        "difficulty": difficulty,
        "questions": [
            {"q": q["question"], "options": q["options"]} for q in qs
        ]
    })

@api_view(['POST'])
def submit_skill_test(request):
    email = (request.data.get("email") or "").lower()
    skill = (request.data.get("skill") or "").strip()
    answers = request.data.get("answers") or []  # array of indices
    if not email or not skill or not isinstance(answers, list):
        return Response({"error":"email, skill and answers[] required"}, status=400)
    
    # Get attempt number for THIS SPECIFIC SKILL to determine difficulty for grading
    user = users_collection.find_one({"email": email}) or {}
    skill_tests = user.get("skill_tests", {})
    skill_data = skill_tests.get(skill, {})
    attempts = skill_data.get("attempts", 1)  # This is per-skill attempts
    difficulty = min(attempts, 5)  # Use the same difficulty that was used when generating
    
    qs = _generate_quiz_for_skill(skill, num_q=10, difficulty=difficulty)
    correct = 0
    for i, q in enumerate(qs):
        a = answers[i] if i < len(answers) else None
        if isinstance(a, int) and a == q["correct_index"]:
            correct += 1
    score = int(round((correct / len(qs)) * 100))
    
    # Determine level based on score and attempts for THIS skill
    level = _get_skill_level(score, attempts)
    
    # Update skill test data for THIS SPECIFIC SKILL (not overall)
    users_collection.update_one(
        {"email": email},
        {"$set": {
            f"skill_tests.{skill}.score": score,
            f"skill_tests.{skill}.level": level,
            f"skill_tests.{skill}.ts": int(time.time()),
            f"skill_tests.{skill}.last_attempt": int(time.time())
        }},
        upsert=True
    )
    
    return Response({
        "email": email,
        "skill": skill,
        "score": score,
        "level": level,
        "attempt": attempts,  # This is the attempt number for this specific skill
        "total": len(qs)
    })

@api_view(['POST'])
def request_to_teach(request):
    """
    Create a teach request from a learner to a tutor. Stores under the tutor's document.
    Expected body: { requester_email, tutor_email, query, skill }
    """
    data = request.data
    requester = (data.get("requester_email") or "").lower()
    tutor = (data.get("tutor_email") or "").lower()
    query = (data.get("query") or "").strip()
    skill = (data.get("skill") or "").strip()
    if not requester or not tutor:
        return Response({"error":"requester_email and tutor_email required"}, status=400)
    payload = {
        "requester_email": requester,
        "query": query,
        "skill": skill,
        "ts": int(time.time())
    }
    users_collection.update_one({"email": tutor}, {"$push": {"incoming_requests": payload}}, upsert=True)
    return Response({"message":"Request sent","to": tutor, "skill": skill})
from rest_framework.decorators import api_view
from rest_framework.response import Response
from backend.db import users_collection

@api_view(['POST'])
def signup_view(request):
    data = request.data
    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    department = data.get("department")
    year_of_study = data.get("year_of_study")
    preferred_mode = data.get("preferred_mode")

    if not name or not email or not password:
        return Response({"error": "All fields are required"}, status=400)
    
    # Institutional email check
    if not email.endswith("@vvce.ac.in"):
        return Response({"error": "Only @vvce.ac.in emails allowed"}, status=403)
    
    # Check if user exists
    existing_user = users_collection.find_one({"email": email})
    if existing_user:
        return Response({"error": "User already exists"}, status=409)
    
    users_collection.insert_one({
        "name": name,
        "email": email,
        "password": password,  # In production: hash this with bcrypt
        "verified": True,
        "department": department,
        "year_of_study": year_of_study,
        "preferred_mode": preferred_mode,
        "skills_can_teach": [],
        "skills_want_to_learn": []
    })
    return Response({"message": "Signup successful!"})

@api_view(['POST'])
def login_view(request):
    data = request.data
    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return Response({"error": "Email and password required"}, status=400)

    # check if user exists
    user = users_collection.find_one({"email": email})
    if not user:
        return Response({"error": "User not found"}, status=404)

    # simple password check (in real project use hashing)
    if user.get("password") != password:
        return Response({"error": "Invalid password"}, status=401)

    # Skip OTP verification for now

    return Response({
        "message": "Login successful!",
        "user": {
            "name": user.get("name"),
            "email": user.get("email"),
            "skills_can_teach": user.get("skills_can_teach", []),
            "skills_want_to_learn": user.get("skills_want_to_learn", [])
        }
    })


